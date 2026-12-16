"""FAISS vector store management for reference legal clauses."""

from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import threading
from typing import Any

import sys

os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

_DISABLE_FAISS = os.environ.get(
    "LEGALEASE_DISABLE_FAISS", "1" if sys.platform == "win32" else "0"
).lower() in ("1", "true", "yes")

_FAISS_AVAILABLE = False
faiss = None
if not _DISABLE_FAISS:
    try:
        import faiss  # type: ignore
        _FAISS_AVAILABLE = True
    except Exception:
        faiss = None
        _FAISS_AVAILABLE = False
import numpy as np

from backend.ingestion.template_loader import ReferenceClause, load_reference_clauses
from backend.retrieval.embeddings import EmbeddingService


TEMPLATE_VERSION = "v1"
_INDEX_LOCK = threading.RLock()
_LOADED_META_CACHE: dict[tuple[str, str], tuple[str, dict[str, Any], list[dict[str, Any]], np.ndarray | None, Any]] = {}


class ReferenceVectorStore:
    """Persists and queries FAISS cosine-similarity index over reference clauses."""

    def __init__(
        self,
        vectorstore_dir: Path,
        templates_dir: Path,
        embedding_service: EmbeddingService | None = None,
    ) -> None:
        self.vectorstore_dir = vectorstore_dir
        self.templates_dir = templates_dir
        self.embedding_service = embedding_service or EmbeddingService()
        self.index_path = self.vectorstore_dir / "reference_clauses.faiss"
        self.vectors_path = self.vectorstore_dir / "reference_vectors.npy"
        self.meta_path = self.vectorstore_dir / "reference_clauses.json"
        self.index: Any = None
        self.vectors: np.ndarray | None = None
        self.records: list[dict[str, Any]] = []
        self.metadata: dict[str, Any] = {}

    def _compute_templates_stat_sig(self) -> tuple[tuple[str, int, int], ...]:
        """Lightweight (path, mtime_ns, size) signature to detect template edits without reading file bytes."""
        if not self.templates_dir.exists():
            return ()
        files = sorted(
            p for p in self.templates_dir.rglob("*")
            if p.is_file() and p.suffix.lower() in {".txt", ".md"}
        )
        sig: list[tuple[str, int, int]] = []
        for path in files:
            st = path.stat()
            sig.append((path.relative_to(self.templates_dir).as_posix(), st.st_mtime_ns, st.st_size))
        return tuple(sig)

    def _compute_templates_hash(self) -> str:
        """Compute deterministic SHA-256 over all template files in templates_dir."""
        digest = hashlib.sha256()
        if not self.templates_dir.exists():
            return digest.hexdigest()
        files = sorted(
            p for p in self.templates_dir.rglob("*")
            if p.is_file() and p.suffix.lower() in {".txt", ".md"}
        )
        for path in files:
            rel = path.relative_to(self.templates_dir).as_posix()
            digest.update(rel.encode("utf-8"))
            digest.update(b"\x00")
            digest.update(path.read_bytes())
            digest.update(b"\x00")
        return digest.hexdigest()

    def build_index(self) -> int:
        """Load reference templates, embed clauses, and build + persist FAISS index."""
        with _INDEX_LOCK:
            cache_key = (str(self.vectorstore_dir), str(self.templates_dir))
            _LOADED_META_CACHE.pop(cache_key, None)
            clauses: list[ReferenceClause] = load_reference_clauses(self.templates_dir)
            self.vectorstore_dir.mkdir(parents=True, exist_ok=True)
            template_hash = self._compute_templates_hash()

            if not clauses:
                self.index = None
                self.records = []
                self.metadata = {}
                return 0

            texts = [
                f"{c.contract_type} | {c.category} | {c.title}\n{c.text}"
                for c in clauses
            ]
            vectors = np.array(self.embedding_service.embed_documents(texts), dtype=np.float32)
            norms = np.linalg.norm(vectors, axis=1, keepdims=True)
            norms[norms == 0] = 1.0
            vectors = vectors / norms
            self.vectors = vectors

            dim = int(vectors.shape[1])
            if _FAISS_AVAILABLE and faiss is not None:
                try:
                    index = faiss.IndexFlatIP(dim)
                    index.add(vectors)
                    self.index = index
                    faiss.write_index(self.index, str(self.index_path))
                except Exception:
                    self.index = None
            else:
                self.index = None

            np.save(str(self.vectors_path), self.vectors)
            self.records = [asdict(c) for c in clauses]
            self.metadata = {
                "embedding_backend": self.embedding_service.backend_name,
                "embedding_model": self.embedding_service.model_name,
                "embedding_dimension": dim,
                "is_semantic_embeddings": self.embedding_service.is_semantic,
                "embedding_label": self.embedding_service.embedding_label,
                "template_version": TEMPLATE_VERSION,
                "template_hash": template_hash,
                "count": len(self.records),
            }

            self.meta_path.write_text(
                json.dumps(
                    {
                        **self.metadata,
                        "records": self.records,
                    },
                    indent=2,
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            _LOADED_META_CACHE[cache_key] = (
                (template_hash, self._compute_templates_stat_sig()),
                dict(self.metadata),
                list(self.records),
                self.vectors,
                self.index,
            )
            return len(self.records)

    def ensure_loaded(self) -> None:
        """Load existing FAISS index or numpy vectors if valid and fresh, else rebuild from templates."""
        with _INDEX_LOCK:
            current_backend = self.embedding_service.backend_name
            current_model = self.embedding_service.model_name
            current_dim = self.embedding_service.embedding_dimension
            stat_sig = self._compute_templates_stat_sig()

            cache_key = (str(self.vectorstore_dir), str(self.templates_dir))
            if (
                (self.index is not None or self.vectors is not None)
                and self.records
                and self.metadata.get("_stat_sig") == stat_sig
                and self.metadata.get("embedding_backend") == current_backend
                and self.metadata.get("embedding_model") == current_model
                and self.metadata.get("embedding_dimension") == current_dim
            ):
                return

            cached = _LOADED_META_CACHE.get(cache_key)
            if cached is not None:
                c_key_meta, c_meta, c_records, c_vecs, c_idx = cached
                _, c_stat_sig = c_key_meta if isinstance(c_key_meta, tuple) else ("", None)
                if (
                    c_stat_sig == stat_sig
                    and (c_idx is not None or c_vecs is not None)
                    and c_meta.get("embedding_backend") == current_backend
                    and c_meta.get("embedding_model") == current_model
                    and c_meta.get("embedding_dimension") == current_dim
                    and self.meta_path.exists()
                ):
                    self.metadata = dict(c_meta)
                    self.records = list(c_records)
                    self.vectors = c_vecs
                    self.index = c_idx
                    return

            current_hash = self._compute_templates_hash()

            if self.meta_path.exists() and (self.index_path.exists() or self.vectors_path.exists()):
                try:
                    meta = json.loads(self.meta_path.read_text(encoding="utf-8"))
                    matches_meta = (
                        meta.get("embedding_backend") == current_backend
                        and meta.get("embedding_model") == current_model
                        and meta.get("embedding_dimension") == current_dim
                        and meta.get("template_version") == TEMPLATE_VERSION
                        and meta.get("template_hash") == current_hash
                    )
                    if matches_meta:
                        if self.vectors_path.exists():
                            self.vectors = np.load(str(self.vectors_path))
                        self.records = meta.get("records", [])
                        self.metadata = {k: v for k, v in meta.items() if k != "records"}
                        self.metadata["_stat_sig"] = stat_sig
                        if _FAISS_AVAILABLE and faiss is not None and self.index_path.exists():
                            try:
                                loaded_index = faiss.read_index(str(self.index_path))
                                if int(loaded_index.d) == current_dim and loaded_index.ntotal == len(self.records):
                                    self.index = loaded_index
                            except Exception:
                                self.index = None
                        if self.index is None and self.vectors is None:
                            # Metadata matches but nothing searchable loaded (e.g. only a FAISS file
                            # exists while FAISS is disabled on this platform): rebuild below.
                            raise ValueError("No usable vectors on disk")
                        _LOADED_META_CACHE[cache_key] = (
                            (current_hash, stat_sig),
                            dict(self.metadata),
                            list(self.records),
                            self.vectors,
                            self.index,
                        )
                        return
                except Exception:
                    pass

            self.build_index()
            self.metadata["_stat_sig"] = stat_sig
            _LOADED_META_CACHE[cache_key] = (
                (self.metadata.get("template_hash", ""), stat_sig),
                dict(self.metadata),
                list(self.records),
                self.vectors,
                self.index,
            )

    def search(
        self,
        query: str,
        top_k: int = 3,
        contract_type: str | None = None,
        category: str | None = None,
        min_similarity: float = 0.05,
    ) -> list[dict[str, Any]]:
        """Retrieve top-k similar reference clauses with metadata filtering."""
        self.ensure_loaded()
        if (self.index is None and self.vectors is None) or not self.records:
            return []

        query_vec = np.array([self.embedding_service.embed_query(query)], dtype=np.float32)
        dim = int(query_vec.shape[1])
        index_d = int(self.index.d) if (self.index is not None) else (self.vectors.shape[1] if self.vectors is not None else dim)
        if dim != index_d:
            self.build_index()
            if (self.index is None and self.vectors is None) or not self.records:
                return []
            query_vec = np.array([self.embedding_service.embed_query(query)], dtype=np.float32)

        search_k = min(len(self.records), max(top_k * 5, 15))

        if self.index is not None and _FAISS_AVAILABLE and faiss is not None:
            faiss.normalize_L2(query_vec)
            scores, indices = self.index.search(query_vec, search_k)
            score_arr = scores[0]
            idx_arr = indices[0]
        elif self.vectors is not None and len(self.vectors) > 0:
            q_norm = query_vec / max(float(np.linalg.norm(query_vec)), 1e-9)
            raw_scores = np.dot(self.vectors, q_norm[0])
            sorted_idx = np.argsort(-raw_scores)[:search_k]
            score_arr = raw_scores[sorted_idx]
            idx_arr = sorted_idx
        else:
            return []

        candidates: list[dict[str, Any]] = []
        for score, idx in zip(score_arr, idx_arr):
            if idx < 0 or idx >= len(self.records):
                continue
            sim = float(score)
            if sim < min_similarity:
                continue

            rec = dict(self.records[idx])
            # Mild domain alignment boost when contract type or category matches
            boost = 0.0
            if contract_type and rec.get("contract_type", "").lower() == contract_type.lower():
                boost += 0.12
            if category and rec.get("category", "").lower() == category.lower():
                boost += 0.18

            rec["similarity_score"] = round(min(1.0, max(0.0, sim)), 4)
            rec["_rank_score"] = sim + boost
            candidates.append(rec)

        # Prevent comparing against arbitrary unrelated clauses when category doesn't match
        if category and category != "Other":
            cat_matches = [
                c for c in candidates if c.get("category", "").lower() == category.lower()
            ]
            if cat_matches:
                candidates = cat_matches

        candidates.sort(key=lambda item: item["_rank_score"], reverse=True)
        results = candidates[:top_k]
        for item in results:
            item.pop("_rank_score", None)
        return results

