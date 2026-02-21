import chromadb
import logging

logger = logging.getLogger(__name__)

class VectorDBService:
    def __init__(self, db_path='./chroma_db', collection_name='video_chunks'):
        try:
            if not db_path:
                raise ValueError("Database path is required")
            
            self.client = chromadb.PersistentClient(path=db_path)
            self.collection_name = collection_name
            
            try:
                self.collection = self.client.get_collection(name=collection_name)
                count = self.collection.count()
                logger.info(f"✓ ChromaDB connected: {count} chunks available in '{collection_name}'")
            except Exception as e:
                logger.error(f"Collection '{collection_name}' not found. Please create it first.")
                raise ValueError(f"Collection '{collection_name}' does not exist")
            
        except Exception as e:
            logger.error(f"ChromaDB initialization failed: {str(e)}")
            raise
    
    def search(self, query_embedding, top_k=5):
        try:
            if not query_embedding:
                raise ValueError("Query embedding cannot be empty")
            
            if not isinstance(query_embedding, list):
                raise ValueError("Query embedding must be a list")
            
            if top_k < 1:
                raise ValueError("top_k must be at least 1")
            
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k
            )
            
            logger.info(f"✓ Search returned {len(results['documents'][0])} results")
            return results
            
        except Exception as e:
            logger.error(f"Vector search error: {str(e)}")
            raise
    
    def search_with_filter(self, query_embedding, top_k=5, where=None):
        try:
            if not query_embedding:
                raise ValueError("Query embedding cannot be empty")
            
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where
            )
            
            logger.info(f"✓ Filtered search returned {len(results['documents'][0])} results")
            return results
            
        except Exception as e:
            logger.error(f"Filtered search error: {str(e)}")
            raise
    
    def get_count(self):
        try:
            count = self.collection.count()
            return count
        except Exception as e:
            logger.error(f"Count error: {str(e)}")
            return 0
    
    def get_by_id(self, ids):
        try:
            if not ids:
                raise ValueError("IDs cannot be empty")
            
            if isinstance(ids, str):
                ids = [ids]
            
            results = self.collection.get(ids=ids)
            return results
            
        except Exception as e:
            logger.error(f"Get by ID error: {str(e)}")
            raise
    
    def peek(self, limit=10):
        try:
            results = self.collection.peek(limit=limit)
            return results
        except Exception as e:
            logger.error(f"Peek error: {str(e)}")
            raise
    
    def get_collection_info(self):
        try:
            return {
                'name': self.collection_name,
                'count': self.collection.count(),
                'metadata': self.collection.metadata
            }
        except Exception as e:
            logger.error(f"Get info error: {str(e)}")
            return {}
    
    def health_check(self):
        try:
            count = self.collection.count()
            return {
                'status': 'healthy',
                'collection': self.collection_name,
                'count': count,
                'connected': True
            }
        except Exception as e:
            logger.error(f"Health check failed: {str(e)}")
            return {
                'status': 'unhealthy',
                'collection': self.collection_name,
                'count': 0,
                'connected': False,
                'error': str(e)
            }