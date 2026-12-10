import os
import numpy as np
from typing import List, Dict, Tuple, Optional, Any
from reid.extractor import ReIDExtractor

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

class ReIDManager:
    """
    Person Re-Identification (Re-ID) Manager using FAISS Vector Index.
    Maintains a gallery of global identities (P1, P2, P17, etc.),
    performs cosine similarity search on embeddings, and links tracks across cameras.
    """
    def __init__(
        self,
        similarity_threshold: float = 0.75,
        embedding_dim: int = 512,
        max_embeddings_per_person: int = 15,
        db_manager=None
    ):
        self.similarity_threshold = similarity_threshold
        self.embedding_dim = embedding_dim
        self.max_embeddings_per_person = max_embeddings_per_person
        self.db = db_manager
        
        # Initialize Feature Extractor
        self.extractor = ReIDExtractor(embedding_dim=embedding_dim)
        
        # Gallery metadata: {person_id: {"embeddings": List[np.ndarray], "representative": np.ndarray, "cameras": set()}}
        self.gallery: Dict[str, Dict[str, Any]] = {}
        
        # Global ID counter
        self._next_id = 1
        
        # FAISS Index for Inner Product (Cosine similarity for L2-normalized vectors)
        self.index = None
        self.index_id_map: List[str] = []  # Maps FAISS index rows to global_person_id
        self._rebuild_faiss_index()

    def _rebuild_faiss_index(self):
        """Rebuilds the FAISS index from all gallery embeddings."""
        if not FAISS_AVAILABLE:
            return

        self.index = faiss.IndexFlatIP(self.embedding_dim)
        self.index_id_map = []
        
        all_embeddings = []
        for pid, data in self.gallery.items():
            for emb in data["embeddings"]:
                all_embeddings.append(emb)
                self.index_id_map.append(pid)
                
        if all_embeddings:
            emb_matrix = np.vstack(all_embeddings).astype(np.float32)
            self.index.add(emb_matrix)

    def _search_faiss(self, query_embedding: np.ndarray, top_k: int = 5) -> List[Tuple[str, float]]:
        """Queries FAISS index for top-k matching identities."""
        if not FAISS_AVAILABLE or self.index is None or self.index.ntotal == 0:
            return self._search_numpy(query_embedding, top_k)

        query = query_embedding.reshape(1, -1).astype(np.float32)
        k = min(top_k, self.index.ntotal)
        similarities, indices = self.index.search(query, k)
        
        matches: Dict[str, float] = {}
        for sim, idx in zip(similarities[0], indices[0]):
            if idx >= 0 and idx < len(self.index_id_map):
                pid = self.index_id_map[idx]
                if pid not in matches or sim > matches[pid]:
                    matches[pid] = float(sim)
                    
        sorted_matches = sorted(matches.items(), key=lambda x: x[1], reverse=True)
        return sorted_matches

    def _search_numpy(self, query_embedding: np.ndarray, top_k: int = 5) -> List[Tuple[str, float]]:
        """NumPy fallback for cosine similarity search when FAISS is unavailable."""
        if not self.gallery:
            return []

        matches: Dict[str, float] = {}
        for pid, data in self.gallery.items():
            # Compute max cosine similarity against all gallery embeddings for this person
            embs = np.vstack(data["embeddings"])
            sims = np.dot(embs, query_embedding)
            max_sim = float(np.max(sims))
            matches[pid] = max_sim

        sorted_matches = sorted(matches.items(), key=lambda x: x[1], reverse=True)
        return sorted_matches[:top_k]

    def match_or_register(
        self,
        crop: np.ndarray,
        camera_id: str,
        timestamp: str,
        local_track_id: Optional[int] = None
    ) -> Tuple[str, float, bool]:
        """
        Takes a person crop image, extracts its Re-ID embedding, searches the FAISS gallery,
        and assigns either an existing Global Person ID or creates a new one.

        Returns:
            Tuple of (global_person_id, match_similarity, is_new_person)
        """
        # Step 1: Extract feature embedding
        embedding = self.extractor.extract_crop(crop)
        
        # Step 2: Query FAISS gallery
        matches = self._search_faiss(embedding, top_k=5)
        
        best_id = None
        best_sim = 0.0
        is_new = False

        if matches and matches[0][1] >= self.similarity_threshold:
            # Match found with existing global identity
            best_id, best_sim = matches[0]
            self.add_embedding_to_person(best_id, embedding, camera_id, timestamp)
            
            # Log cross-camera match event if coming from a different camera
            if self.db is not None:
                last_cams = self.gallery[best_id]["cameras"]
                if camera_id not in last_cams:
                    self.db.log_event(
                        event_type="CROSS_CAMERA_MATCH",
                        camera_id=camera_id,
                        timestamp=timestamp,
                        global_person_id=best_id,
                        local_track_id=local_track_id,
                        details=f"Matched {best_id} on {camera_id} (sim={best_sim:.2f}, prior cams={list(last_cams)})"
                    )
        else:
            # No confident match -> register a new global identity
            best_id = f"P{self._next_id}"
            self._next_id += 1
            best_sim = matches[0][1] if matches else 0.0
            is_new = True
            
            self.gallery[best_id] = {
                "embeddings": [embedding],
                "representative": embedding,
                "cameras": {camera_id},
                "first_seen": timestamp,
                "last_seen": timestamp
            }
            
            if self.db is not None:
                self.db.register_or_update_person(best_id, camera_id, timestamp)
                self.db.log_event(
                    event_type="NEW_PERSON_REGISTERED",
                    camera_id=camera_id,
                    timestamp=timestamp,
                    global_person_id=best_id,
                    local_track_id=local_track_id,
                    details=f"Registered new global identity {best_id}"
                )

        # Update FAISS index
        self._rebuild_faiss_index()

        # Persist embedding to DB
        if self.db is not None:
            self.db.store_embedding(best_id, camera_id, timestamp, embedding)
            self.db.register_or_update_person(best_id, camera_id, timestamp)

        return best_id, best_sim, is_new

    def add_embedding_to_person(
        self,
        global_person_id: str,
        embedding: np.ndarray,
        camera_id: str,
        timestamp: str
    ):
        """Adds a new embedding sample to an existing person's gallery."""
        if global_person_id not in self.gallery:
            return

        data = self.gallery[global_person_id]
        data["embeddings"].append(embedding)
        if len(data["embeddings"]) > self.max_embeddings_per_person:
            data["embeddings"].pop(0)

        # Update representative embedding as normalized mean
        mean_emb = np.mean(data["embeddings"], axis=0)
        norm = np.linalg.norm(mean_emb)
        if norm > 1e-6:
            data["representative"] = mean_emb / norm

        data["cameras"].add(camera_id)
        data["last_seen"] = timestamp

    def get_gallery_summary(self) -> List[Dict[str, Any]]:
        """Returns gallery details for all registered global persons."""
        summary = []
        for pid, d in self.gallery.items():
            summary.append({
                "global_person_id": pid,
                "total_embeddings": len(d["embeddings"]),
                "cameras_seen": list(d["cameras"]),
                "first_seen": d["first_seen"],
                "last_seen": d["last_seen"]
            })
        return summary
