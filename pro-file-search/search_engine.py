import os
import pickle
import numpy as np
import faiss
import threading
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer
import config
from indexer import get_files_to_index, load_file_content, recursive_chunking

class SearchEngine:
    def __init__(self):
        self.embedding_model = None
        self.bm25 = None
        self.doc_chunks = []      # List of text chunks
        self.doc_metadata = []    # List of {'path': str, 'chunk_id': int}
        self.faiss_index = None
        self.lock = threading.Lock() # Ensure thread safety
        
        # Load existing index if available
        self.load_index()

    def load_index(self):
        """Loads index from disk if it exists."""
        if os.path.exists(config.INDEX_FILE) and os.path.exists(config.VECTOR_DB_PATH):
            print("Loading existing index...")
            with open(config.INDEX_FILE, 'rb') as f:
                data = pickle.load(f)
                self.bm25 = data['bm25']
                self.doc_chunks = data['chunks']
                self.doc_metadata = data['metadata']
            
            self.faiss_index = faiss.read_index(config.VECTOR_DB_PATH)
            
            # Load model lazily only if needed (for query encoding)
            print("Index loaded successfully.")
            return True
        return False

    def update_index(self):
        """Checks for new files and removed files, updating the index incrementally."""
        files = get_files_to_index()
        files_set = set(files)
        
        # 1. Detect Changes
        existing_paths = set(m['path'] for m in self.doc_metadata)
        new_files = [f for f in files if f not in existing_paths]
        removed_files = [f for f in existing_paths if f not in files_set]
        
        if not new_files and not removed_files:
            return False # No updates needed
            
        print(f"Update Check: {len(new_files)} new, {len(removed_files)} removed.")
        
        # 2. Handle Deletions First (If any)
        if removed_files:
            with self.lock:
                print(f"Purging {len(removed_files)} deleted files from index...")
                # Filter out chunks and metadata
                new_all_chunks = []
                new_all_metadata = []
                for chunk, meta in zip(self.doc_chunks, self.doc_metadata):
                    if meta['path'] not in removed_files:
                        new_all_chunks.append(chunk)
                        new_all_metadata.append(meta)
                
                self.doc_chunks = new_all_chunks
                self.doc_metadata = new_all_metadata
                
                # Rebuild FAISS and BM25 from scratch (safest for deletions)
                if not self.doc_chunks:
                    self.faiss_index = None
                    self.bm25 = None
                else:
                    # Rebuild BM25
                    tokenized_corpus = [doc.lower().split() for doc in self.doc_chunks]
                    self.bm25 = BM25Okapi(tokenized_corpus)
                    
                    # Rebuild FAISS
                    if not self.embedding_model:
                        self.embedding_model = SentenceTransformer(config.EMBEDDING_MODEL)
                    all_embeddings = self.embedding_model.encode(self.doc_chunks, show_progress_bar=True)
                    all_embeddings = np.array(all_embeddings).astype('float32')
                    dimension = all_embeddings.shape[1]
                    self.faiss_index = faiss.IndexFlatL2(dimension)
                    self.faiss_index.add(all_embeddings)
                
                self.save_index()
                # If we only had removals, we are done
                if not new_files:
                    return True

        # 3. Handle Additions
        new_chunks = []
        new_metadata = []
        
        for fpath in new_files:
            print(f"I-Processing: {os.path.basename(fpath)}")
            file_data = load_file_content(fpath)
            if not file_data: continue
            
            for page_content, page_num in file_data:
                if not page_content.strip(): continue
                chunks = recursive_chunking(page_content)
                for i, chunk in enumerate(chunks):
                    new_chunks.append(chunk)
                    new_metadata.append({
                        'path': fpath, 
                        'chunk_id': i,
                        'page': page_num
                    })

        if not new_chunks:
            return True if removed_files else False

        # Compute Embeddings
        if not self.embedding_model:
            self.embedding_model = SentenceTransformer(config.EMBEDDING_MODEL)
            
        new_embeddings = self.embedding_model.encode(new_chunks, show_progress_bar=True)
        new_embeddings = np.array(new_embeddings).astype('float32')
        
        # Merge Additions
        with self.lock:
            self.doc_chunks.extend(new_chunks)
            self.doc_metadata.extend(new_metadata)
            
            if self.faiss_index is None:
                dimension = new_embeddings.shape[1]
                self.faiss_index = faiss.IndexFlatL2(dimension)
            
            self.faiss_index.add(new_embeddings)
            
            tokenized_corpus = [doc.lower().split() for doc in self.doc_chunks]
            self.bm25 = BM25Okapi(tokenized_corpus)
            self.save_index()
            
        print(f"Incremental Update Complete! Added {len(new_chunks)} chunks.")
        return True

    def save_index(self):
        """Helper to save current index to disk."""
        os.makedirs(os.path.dirname(config.INDEX_FILE), exist_ok=True)
        with open(config.INDEX_FILE, 'wb') as f:
            pickle.dump({
                'bm25': self.bm25,
                'chunks': self.doc_chunks,
                'metadata': self.doc_metadata
            }, f)
        faiss.write_index(self.faiss_index, config.VECTOR_DB_PATH)

    def build_index(self):
        """Standard Indexing Pipeline: Read -> Chunk -> Embed -> Save."""
        print("Starting Indexing Process...")
        files = get_files_to_index()
        
        all_chunks = []
        all_metadata = []
        
        # 1. Processing Files
        for fpath in files:
            print(f"Processing: {os.path.basename(fpath)}")
            file_data = load_file_content(fpath) # Now returns list of (content, page_num)
            if not file_data:
                continue
            
            for page_content, page_num in file_data:
                if not page_content.strip():
                    continue
                
                chunks = recursive_chunking(page_content)
                for i, chunk in enumerate(chunks):
                    all_chunks.append(chunk)
                    all_metadata.append({
                        'path': fpath, 
                        'chunk_id': i,
                        'page': page_num
                    })

        if not all_chunks:
            print("No text found in files!")
            return

        self.doc_chunks = all_chunks
        self.doc_metadata = all_metadata
        
        # 2. Build BM25 Index (Tokenize first)
        print("Building BM25 Index...")
        tokenized_corpus = [doc.lower().split() for doc in all_chunks]
        self.bm25 = BM25Okapi(tokenized_corpus)

        # 3. Build FAISS Index
        print("Building Vector Index (This may take a moment)...")
        self.embedding_model = SentenceTransformer(config.EMBEDDING_MODEL)
        embeddings = self.embedding_model.encode(all_chunks, show_progress_bar=True)
        embeddings = np.array(embeddings).astype('float32')
        
        # Create FAISS index
        dimension = embeddings.shape[1]
        self.faiss_index = faiss.IndexFlatL2(dimension)
        self.faiss_index.add(embeddings)

        # 4. Save Everything
        os.makedirs(os.path.dirname(config.INDEX_FILE), exist_ok=True)
        with open(config.INDEX_FILE, 'wb') as f:
            pickle.dump({
                'bm25': self.bm25,
                'chunks': self.doc_chunks,
                'metadata': self.doc_metadata
            }, f)
        
        faiss.write_index(self.faiss_index, config.VECTOR_DB_PATH)
        print("Indexing Complete! Saved to disk.")

    def search(self, query, top_k=5, mode='hybrid'):
        """
        Search with Score Fusion:
        Combines Semantic (FAISS) and Keyword (BM25) scores into a single unified score.
        """
        if not self.bm25:
            print("Index not found. Please build index first.")
            return []

        # 1. Get Keyword Scores for ALL chunks
        tokenized_query = query.lower().split()
        bm25_scores = self.bm25.get_scores(tokenized_query)
        max_bm25 = np.max(bm25_scores) if np.max(bm25_scores) > 0 else 1.0

        # 2. Get Top Semantic Results
        if not self.embedding_model:
            self.embedding_model = SentenceTransformer(config.EMBEDDING_MODEL)
        
        query_vec = self.embedding_model.encode([query]).astype('float32')
        # We search for more than top_k to find overlaps
        sem_distances, sem_indices = self.faiss_index.search(query_vec, top_k * 2)

        # 3. Combine Scores (Score Fusion)
        combined_results = []
        seen_indices = set()

        # Process Semantic Top Results and add their Keyword score
        for i, idx in enumerate(sem_indices[0]):
            if idx == -1 or idx >= len(self.doc_chunks): continue
            
            s_score = 1 / (1 + sem_distances[0][i]) # 0 to 1
            k_score = bm25_scores[idx] / max_bm25    # Normalized 0 to 1
            
            # Combine: 50% Semantic + 50% Keyword
            final_score = (s_score * 0.5) + (k_score * 0.5)
            
            combined_results.append({
                'content': self.doc_chunks[idx],
                'metadata': self.doc_metadata[idx],
                'score': float(final_score),
                'type': 'Hybrid (Balanced)'
            })
            seen_indices.add(idx)

        # Add remaining Top Keyword Results (that weren't in Semantic Top)
        top_k_indices = np.argsort(bm25_scores)[::-1][:top_k]
        for idx in top_k_indices:
            if idx not in seen_indices:
                k_score = bm25_scores[idx] / max_bm25
                # For these, we don't have the exact semantic distance, so we give a small bonus if it is high
                final_score = k_score * 0.5 
                
                combined_results.append({
                    'content': self.doc_chunks[idx],
                    'metadata': self.doc_metadata[idx],
                    'score': float(final_score),
                    'type': 'Keyword-Heavy'
                })

        # Sort combined results by the NEW fused score
        combined_results.sort(key=lambda x: x['score'], reverse=True)
        return combined_results[:top_k]

if __name__ == "__main__":
    # Test script
    engine = SearchEngine()
    if not engine.bm25:
        engine.build_index()
    
    print("\n--- Test Search: 'Symptoms' ---")
    res = engine.search("symptoms")
    for r in res:
        print(f"[{r['type']}] {os.path.basename(r['metadata']['path'])}: {r['content'][:50]}...")
