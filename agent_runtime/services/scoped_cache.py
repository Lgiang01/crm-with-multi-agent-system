"""
Phase 09 WP3: Scoped Guidance Cache Service.
Enforces High-Performance Scoped Caching with Natural CAS Pointer Invalidation.

Cache key composition:
guidance:{actor_scope}:{query_hash}:{active_pointer_token}:{release_version}
- actor_scope: f"{actor.user_id}_{actor.department_id}_{sorted(actor.group_ids)}"
- query_hash: SHA-256 of normalized query
- active_pointer_token: KnowledgeActivePointer version_token (auto-bust on CAS swap)
- release_version: Model or guidance release version (e.g. "v1.0.0")
- TTL: 300 seconds default
"""

import hashlib
import json
import logging
from typing import Any, Dict, List, Optional, Set

from django.core.cache import cache

from agent_runtime.dto.sales_guidance_dtos import SalesGuidanceResponseDTO
from agent_runtime.models.knowledge_index import KnowledgeActivePointer
from agent_runtime.policy.actor_context import ActorContext

logger = logging.getLogger(__name__)


class ScopedGuidanceCache:
    """
    Partitioned scoped caching for cited sales guidance.
    Prevents cross-actor ACL leakage, stale index drift, and cache stampede.
    """

    DEFAULT_TTL: int = 300  # 5 minutes
    DEFAULT_RELEASE_VERSION: str = "v1.0.0"

    # Track keys per actor scope in-memory for precise invalidate_by_actor support
    _ACTOR_KEYS_REGISTRY: Dict[str, Set[str]] = {}

    @classmethod
    def compute_actor_scope(cls, actor: ActorContext) -> str:
        """
        Computes the actor scope identifier according to specification:
        f"{actor.user_id}_{actor.department_id}_{sorted(actor.group_ids)}"
        """
        user_id = getattr(actor, 'user_id', 0)
        dept_id = getattr(actor, 'department_id', None)

        group_ids: List[Any] = []
        if hasattr(actor, 'group_ids') and actor.group_ids:
            for g in actor.group_ids:
                try:
                    group_ids.append(int(g))
                except (ValueError, TypeError):
                    group_ids.append(str(g))
        elif hasattr(actor, 'user') and actor.user and hasattr(actor.user, 'groups'):
            group_ids = list(actor.user.groups.values_list('id', flat=True))
        elif hasattr(actor, 'groups') and actor.groups:
            group_ids = list(actor.groups)

        sorted_groups = sorted(group_ids)
        sorted_groups_str = str(sorted_groups).replace(" ", "")
        return f"{user_id}_{dept_id}_{sorted_groups_str}"

    @classmethod
    def compute_query_hash(cls, query: str) -> str:
        """
        Computes deterministic SHA-256 hash of normalized (stripped and lowercased) query.
        """
        normalized_query = " ".join((query or "").strip().lower().split())
        return hashlib.sha256(normalized_query.encode('utf-8')).hexdigest()

    @classmethod
    def get_active_pointer_token(cls, scope: str = "global") -> str:
        """
        Fetches atomic version_token from KnowledgeActivePointer.
        When CAS promotion swaps the pointer, version_token changes and
        all existing cache keys naturally orphan (Zero-Sweep Natural Invalidation).
        """
        try:
            pointer = KnowledgeActivePointer.objects.only('version_token').filter(scope=scope).first()
            if pointer and pointer.version_token:
                return str(pointer.version_token)
        except Exception as exc:
            logger.warning("Error fetching KnowledgeActivePointer for scope %s: %s", scope, exc)
        return "v0_unindexed"

    @classmethod
    def make_cache_key(
        cls,
        actor: ActorContext,
        query: str,
        scope: str = "global",
        release_version: str = DEFAULT_RELEASE_VERSION,
    ) -> str:
        """
        Constructs the canonical 4-dimensional scoped cache key:
        guidance:{actor_scope}:{query_hash}:{active_pointer_token}:{release_version}
        """
        actor_scope = cls.compute_actor_scope(actor)
        query_hash = cls.compute_query_hash(query)
        pointer_token = cls.get_active_pointer_token(scope=scope)
        return f"guidance:{actor_scope}:{query_hash}:{pointer_token}:{release_version}"

    @classmethod
    def get(cls, key: str) -> Optional[Any]:
        """Retrieves raw cached value from Django cache backend."""
        try:
            return cache.get(key)
        except Exception as exc:
            logger.error("Error reading from cache key %s: %s", key, exc)
            return None

    @classmethod
    def set(cls, key: str, value: Any, timeout: int = DEFAULT_TTL) -> None:
        """Stores value in Django cache backend with TTL."""
        try:
            cache.set(key, value, timeout=timeout)
            # Register key under actor scope for invalidate_by_actor
            parts = key.split(":")
            if len(parts) >= 2:
                actor_scope = parts[1]
                if actor_scope not in cls._ACTOR_KEYS_REGISTRY:
                    cls._ACTOR_KEYS_REGISTRY[actor_scope] = set()
                cls._ACTOR_KEYS_REGISTRY[actor_scope].add(key)
        except Exception as exc:
            logger.error("Error writing to cache key %s: %s", key, exc)

    @classmethod
    def get_guidance(cls, key: str) -> Optional[SalesGuidanceResponseDTO]:
        """
        Retrieves cached SalesGuidanceResponseDTO, returning with cached=True flag.
        """
        raw_val = cls.get(key)
        if raw_val is None:
            return None

        try:
            if isinstance(raw_val, SalesGuidanceResponseDTO):
                return raw_val.model_copy(update={'cached': True})
            elif isinstance(raw_val, dict):
                dto = SalesGuidanceResponseDTO.model_validate(raw_val)
                return dto.model_copy(update={'cached': True})
            elif isinstance(raw_val, str):
                parsed = json.loads(raw_val)
                dto = SalesGuidanceResponseDTO.model_validate(parsed)
                return dto.model_copy(update={'cached': True})
        except Exception as exc:
            logger.warning("Failed to deserialize cached guidance response for key %s: %s", key, exc)
        return None

    @classmethod
    def set_guidance(
        cls,
        key: str,
        response: SalesGuidanceResponseDTO,
        timeout: int = DEFAULT_TTL
    ) -> None:
        """
        Caches a SalesGuidanceResponseDTO as JSON/dict.
        """
        try:
            payload = response.model_dump(mode='json')
            cls.set(key, payload, timeout=timeout)
        except Exception as exc:
            logger.error("Failed to serialize and cache guidance response: %s", exc)

    @classmethod
    def invalidate_by_actor(cls, actor: ActorContext) -> None:
        """
        Invalidates all cached entries belonging to the specified actor.
        """
        actor_scope = cls.compute_actor_scope(actor)
        keys_to_delete = cls._ACTOR_KEYS_REGISTRY.pop(actor_scope, set())
        for k in keys_to_delete:
            try:
                cache.delete(k)
            except Exception as exc:
                logger.debug("Failed to delete cache key %s: %s", k, exc)

    @classmethod
    def invalidate_all(cls) -> None:
        """
        Flushes the guidance cache registry and backend cache.
        """
        cls._ACTOR_KEYS_REGISTRY.clear()
        try:
            cache.clear()
        except Exception as exc:
            logger.error("Error flushing cache: %s", exc)
