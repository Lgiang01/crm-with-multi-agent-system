"""
crm/services/dedup.py

Phase 08 WP1: Candidate Ranking & Entity Resolution Service.
Enforces Invariants:
- INVAR-P08-01: Zero DB Mutation during candidate ranking (read-only queries).
- INVAR-P08-02: Exact match authority always dominates heuristic/vector similarity.
- INVAR-P08-04: No general merge or delete mutations permitted.
- PERM-02: Department scoping and actor permissions.
"""

import dataclasses
import logging
from email.utils import parseaddr
from typing import Any, Dict, List, Optional
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from common.utils.helpers import add_phone_q_params
from crm.models import Company, Contact, Lead, Request
from crm.services.dto import (
    ActorContext,
    CommandResult,
    DedupCandidateDTO,
    DedupProposalDTO,
    EntityNotFoundError,
    PermissionDeniedError,
    check_actor_permission,
    get_revision,
)

logger = logging.getLogger(__name__)


def evaluate_dedup_candidates(
    actor: ActorContext,
    request_id: int,
    rollout_mode: str = 'DRAFT',
    top_k: int = 10,
) -> CommandResult:
    """
    Evaluates and ranks deduplication candidates for an inbound Request.
    Enforces INVAR-P08-01: ZERO DB MUTATION.
    Enforces INVAR-P08-02: Exact match authority always dominates heuristic/vector.
    Enforces PERM-02: Restricts candidate results to actor's accessible department.
    """
    if rollout_mode == 'BOUNDED_AUTO':
        raise PermissionDeniedError("BOUNDED_AUTO is explicitly forbidden in Phase 08.")

    try:
        req = (
            Request.objects.select_related('contact', 'lead', 'company', 'department', 'owner')
            .get(id=request_id)
        )
    except Request.DoesNotExist:
        raise EntityNotFoundError(f"Request #{request_id} does not exist.")

    if not check_actor_permission(actor, req):
        raise PermissionDeniedError(
            f"PERM-02: Actor '{actor.username}' has no access to Request #{request_id}."
        )

    candidates: List[DedupCandidateDTO] = []
    seen_entities = set()

    clean_email = ''
    if req.email:
        _real_name, raw_email = parseaddr(req.email)
        clean_email = raw_email.strip().lower()

    clean_phone = req.phone.strip() if req.phone else ''

    # =========================================================================
    # 1. Authoritative Exact Matches (Score: 1.0, EXACT_MATCH_AUTHORITY)
    # =========================================================================
    # 1.1 Contact exact match on email
    if clean_email:
        c_qs = Contact.objects.filter(
            Q(email__iexact=clean_email) | Q(secondary_email__iexact=clean_email)
        ).select_related('company')
        if not (actor.is_superuser or actor.is_chief or actor.is_superoperator) and actor.department_id:
            c_qs = c_qs.filter(department_id=actor.department_id)

        for c in c_qs:
            entity_key = ('Contact', c.id)
            if entity_key not in seen_entities:
                seen_entities.add(entity_key)
                candidates.append(
                    DedupCandidateDTO(
                        candidate_id=c.id,
                        entity_type='Contact',
                        confidence_score=1.0,
                        match_type='EXACT',
                        matched_fields=['email'],
                        reasoning=f"Exact match on email '{clean_email}' with Contact #{c.id}",
                        evidence_refs=[f"contact:{c.id}:email"],
                        is_exact_match_authority=True,
                        department_id=c.department_id,
                        name=f"{c.first_name} {c.last_name}".strip(),
                        email=c.email or '',
                        phone=c.phone or '',
                        company_name=c.company.full_name if c.company else '',
                        revision=get_revision(c),
                    )
                )

    # 1.2 Lead exact match on email
    if clean_email:
        l_qs = Lead.objects.filter(email__iexact=clean_email)
        if not (actor.is_superuser or actor.is_chief or actor.is_superoperator) and actor.department_id:
            l_qs = l_qs.filter(department_id=actor.department_id)

        for l in l_qs:
            entity_key = ('Lead', l.id)
            if entity_key not in seen_entities:
                seen_entities.add(entity_key)
                candidates.append(
                    DedupCandidateDTO(
                        candidate_id=l.id,
                        entity_type='Lead',
                        confidence_score=1.0,
                        match_type='EXACT',
                        matched_fields=['email'],
                        reasoning=f"Exact match on email '{clean_email}' with Lead #{l.id}",
                        evidence_refs=[f"lead:{l.id}:email"],
                        is_exact_match_authority=True,
                        department_id=l.department_id,
                        name=f"{l.first_name} {l.last_name}".strip(),
                        email=l.email or '',
                        phone=l.phone or '',
                        company_name=l.company_name or '',
                        revision=get_revision(l),
                    )
                )

    # 1.3 Exact match on phone digits
    if clean_phone:
        phone_q = add_phone_q_params(clean_phone)
        if phone_q != Q():
            c_phone_qs = Contact.objects.filter(phone_q).select_related('company')
            if not (actor.is_superuser or actor.is_chief or actor.is_superoperator) and actor.department_id:
                c_phone_qs = c_phone_qs.filter(department_id=actor.department_id)

            for c in c_phone_qs:
                entity_key = ('Contact', c.id)
                if entity_key not in seen_entities:
                    seen_entities.add(entity_key)
                    candidates.append(
                        DedupCandidateDTO(
                            candidate_id=c.id,
                            entity_type='Contact',
                            confidence_score=1.0,
                            match_type='EXACT',
                            matched_fields=['phone'],
                            reasoning=f"Exact match on phone '{clean_phone}' with Contact #{c.id}",
                            evidence_refs=[f"contact:{c.id}:phone"],
                            is_exact_match_authority=True,
                            department_id=c.department_id,
                            name=f"{c.first_name} {c.last_name}".strip(),
                            email=c.email or '',
                            phone=c.phone or '',
                            company_name=c.company.full_name if c.company else '',
                            revision=get_revision(c),
                        )
                    )

            l_phone_qs = Lead.objects.filter(phone_q)
            if not (actor.is_superuser or actor.is_chief or actor.is_superoperator) and actor.department_id:
                l_phone_qs = l_phone_qs.filter(department_id=actor.department_id)

            for l in l_phone_qs:
                entity_key = ('Lead', l.id)
                if entity_key not in seen_entities:
                    seen_entities.add(entity_key)
                    candidates.append(
                        DedupCandidateDTO(
                            candidate_id=l.id,
                            entity_type='Lead',
                            confidence_score=1.0,
                            match_type='EXACT',
                            matched_fields=['phone'],
                            reasoning=f"Exact match on phone '{clean_phone}' with Lead #{l.id}",
                            evidence_refs=[f"lead:{l.id}:phone"],
                            is_exact_match_authority=True,
                            department_id=l.department_id,
                            name=f"{l.first_name} {l.last_name}".strip(),
                            email=l.email or '',
                            phone=l.phone or '',
                            company_name=l.company_name or '',
                            revision=get_revision(l),
                        )
                    )

    # 1.4 Company exact match on full_name
    if req.company_name and req.company_name.strip():
        comp_name = req.company_name.strip()
        comp_qs = Company.objects.filter(full_name__iexact=comp_name)
        if not (actor.is_superuser or actor.is_chief or actor.is_superoperator) and actor.department_id:
            comp_qs = comp_qs.filter(department_id=actor.department_id)

        for comp in comp_qs:
            entity_key = ('Company', comp.id)
            if entity_key not in seen_entities:
                seen_entities.add(entity_key)
                candidates.append(
                    DedupCandidateDTO(
                        candidate_id=comp.id,
                        entity_type='Company',
                        confidence_score=1.0,
                        match_type='EXACT',
                        matched_fields=['company_name'],
                        reasoning=f"Exact match on company name '{comp_name}' with Company #{comp.id}",
                        evidence_refs=[f"company:{comp.id}:full_name"],
                        is_exact_match_authority=True,
                        department_id=comp.department_id,
                        name=comp.full_name,
                        email=comp.email or '',
                        phone=comp.phone or '',
                        company_name=comp.full_name,
                        revision=get_revision(comp),
                    )
                )

    # =========================================================================
    # 2. Heuristic Candidates (Score: 0.85 - 0.95)
    # =========================================================================
    if req.first_name and req.last_name:
        fn, ln = req.first_name.strip(), req.last_name.strip()
        c_name_qs = Contact.objects.filter(
            first_name__iexact=fn, last_name__iexact=ln
        ).select_related('company')
        if not (actor.is_superuser or actor.is_chief or actor.is_superoperator) and actor.department_id:
            c_name_qs = c_name_qs.filter(department_id=actor.department_id)

        for c in c_name_qs:
            entity_key = ('Contact', c.id)
            if entity_key not in seen_entities:
                seen_entities.add(entity_key)
                candidates.append(
                    DedupCandidateDTO(
                        candidate_id=c.id,
                        entity_type='Contact',
                        confidence_score=0.90,
                        match_type='HEURISTIC',
                        matched_fields=['first_name', 'last_name'],
                        reasoning=f"Heuristic name match '{fn} {ln}' with Contact #{c.id}",
                        evidence_refs=[f"contact:{c.id}:name"],
                        is_exact_match_authority=False,
                        department_id=c.department_id,
                        name=f"{c.first_name} {c.last_name}".strip(),
                        email=c.email or '',
                        phone=c.phone or '',
                        company_name=c.company.full_name if c.company else '',
                        revision=get_revision(c),
                    )
                )

        l_name_qs = Lead.objects.filter(first_name__iexact=fn, last_name__iexact=ln)
        if not (actor.is_superuser or actor.is_chief or actor.is_superoperator) and actor.department_id:
            l_name_qs = l_name_qs.filter(department_id=actor.department_id)

        for l in l_name_qs:
            entity_key = ('Lead', l.id)
            if entity_key not in seen_entities:
                seen_entities.add(entity_key)
                candidates.append(
                    DedupCandidateDTO(
                        candidate_id=l.id,
                        entity_type='Lead',
                        confidence_score=0.85,
                        match_type='HEURISTIC',
                        matched_fields=['first_name', 'last_name'],
                        reasoning=f"Heuristic name match '{fn} {ln}' with Lead #{l.id}",
                        evidence_refs=[f"lead:{l.id}:name"],
                        is_exact_match_authority=False,
                        department_id=l.department_id,
                        name=f"{l.first_name} {l.last_name}".strip(),
                        email=l.email or '',
                        phone=l.phone or '',
                        company_name=l.company_name or '',
                        revision=get_revision(l),
                    )
                )

    # Sort strictly: EXACT matches first (1.0), then by confidence desc
    # INVAR-P08-02: Exact match authority always ranks #1
    candidates.sort(key=lambda x: (not x.is_exact_match_authority, -x.confidence_score))

    if top_k and len(candidates) > top_k:
        candidates = candidates[:top_k]

    proposal = DedupProposalDTO(
        request_id=req.id,
        rollout_mode=rollout_mode,
        candidates=candidates,
        generated_at=timezone.now().isoformat(),
        evaluation_metadata={
            'total_candidates': len(candidates),
            'exact_matches': sum(1 for c in candidates if c.is_exact_match_authority),
            'rollout_mode': rollout_mode,
            'actor': actor.username,
        },
    )

    return CommandResult(
        success=True,
        data=proposal,
        message=_("Dedup candidates evaluated successfully (Zero DB Mutation)."),
        revision=get_revision(req),
    )

