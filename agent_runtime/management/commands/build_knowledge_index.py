from django.core.management.base import BaseCommand
from django.utils import timezone

from agent_runtime.models.enums import IndexRunStatus, IndexSlot
from agent_runtime.models.graphrag import GraphRAGChunk
from agent_runtime.models.knowledge_index import KnowledgeIndexRun
from agent_runtime.services.graphrag import (
    OntologyExtractor,
    SourceManifestAdapter,
    TextChunker,
    get_embedding_provider,
)


class Command(BaseCommand):
    help = "Builds a complete GraphRAG-lite knowledge index run (Chunks, Entities, Relations, Embeddings)."

    def add_arguments(self, parser):
        parser.add_argument(
            '--scope',
            type=str,
            default='global',
            help='Retrieval partition scope (default: global).'
        )
        parser.add_argument(
            '--slot',
            type=str,
            default=IndexSlot.BLUE,
            choices=[IndexSlot.BLUE, IndexSlot.GREEN],
            help='Blue/Green index slot (default: BLUE).'
        )
        parser.add_argument(
            '--model-name',
            type=str,
            default='text-embedding-004',
            help='Embedding model name (default: text-embedding-004).'
        )
        parser.add_argument(
            '--dimensions',
            type=int,
            default=768,
            help='Embedding vector dimensions (default: 768).'
        )

    def handle(self, *args, **options):
        scope = options['scope']
        slot = options['slot']
        model_name = options['model_name']
        dimensions = options['dimensions']

        self.stdout.write(self.style.NOTICE(
            f"Starting GraphRAG index build: scope='{scope}', slot='{slot}', model='{model_name}' ({dimensions}d)..."
        ))

        # 1. Initialize KnowledgeIndexRun
        run = KnowledgeIndexRun.objects.create(
            scope=scope,
            slot=slot,
            model_name=model_name,
            dimensions=dimensions,
            status=IndexRunStatus.BUILDING,
        )

        try:
            # 2. Extract sources via SourceManifestAdapter
            adapter = SourceManifestAdapter()
            items, manifest = adapter.extract_all()

            chunker = TextChunker(chunk_size=500, chunk_overlap=50)
            embedder = get_embedding_provider('mock')

            persisted_chunks = []
            for item in items:
                chunks_info = chunker.chunk_text(item['text_content'])
                for c_info in chunks_info:
                    vec = embedder.embed_text(c_info['text_content'])
                    chunk_obj = GraphRAGChunk.objects.create(
                        index_run=run,
                        source_model=item['source_model'],
                        source_id=item['source_id'],
                        source_revision=item['source_revision'],
                        chunk_index=c_info['chunk_index'],
                        text_content=c_info['text_content'],
                        token_count=c_info['token_count'],
                        embedding=vec,
                        allowed_groups=item['allowed_groups'],
                        is_public=item['is_public'],
                    )
                    persisted_chunks.append(chunk_obj)

            # 3. Extract and persist entities & relations with evidence binding
            extractor = OntologyExtractor()
            entities, relations = extractor.extract_and_persist(run, persisted_chunks)

            # 4. Finalize run
            run.manifest = manifest
            run.status = IndexRunStatus.VALIDATING
            run.completed_at = timezone.now()
            run.save(update_fields=['manifest', 'status', 'completed_at'])

            msg = (
                f"Successfully built KnowledgeIndexRun {run.id} [{slot}]: "
                f"{len(persisted_chunks)} chunks, {len(entities)} entities, {len(relations)} relations."
            )
            self.stdout.write(self.style.SUCCESS(msg))
            return str(run.id)

        except Exception as e:
            run.status = IndexRunStatus.FAILED
            run.save(update_fields=['status'])
            self.stdout.write(self.style.ERROR(f"Failed to build knowledge index: {e}"))
            raise
