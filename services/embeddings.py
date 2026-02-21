from sentence_transformers import SentenceTransformer
import logging
import torch

logger = logging.getLogger(__name__)

class EmbeddingService:
    def __init__(self, model_name='all-MiniLM-L6-v2'):
        try:
            device = 'cuda' if torch.cuda.is_available() else 'cpu'
            self.model = SentenceTransformer(model_name, device=device)
            logger.info(f"✓ Embedding model loaded: {model_name} on {device}")
        except Exception as e:
            logger.error(f"Failed to load embedding model: {str(e)}")
            raise
    
    def encode(self, text):
        try:
            if isinstance(text, str):
                text = [text]
            elif not isinstance(text, list):
                raise ValueError("Input must be string or list of strings")
            
            if not text or all(t.strip() == '' for t in text):
                raise ValueError("Input text cannot be empty")
            
            embedding = self.model.encode(text, convert_to_tensor=False)
            
            if len(text) == 1:
                return embedding[0].tolist()
            return [emb.tolist() for emb in embedding]
            
        except Exception as e:
            logger.error(f"Encoding error: {str(e)}")
            raise
    
    def encode_batch(self, texts, batch_size=32):
        try:
            if not isinstance(texts, list):
                raise ValueError("Input must be a list of strings")
            
            embeddings = self.model.encode(
                texts,
                batch_size=batch_size,
                show_progress_bar=True,
                convert_to_tensor=False
            )
            
            return [emb.tolist() for emb in embeddings]
            
        except Exception as e:
            logger.error(f"Batch encoding error: {str(e)}")
            raise
    
    def get_model_info(self):
        return {
            'model_name': self.model._model_card_vars.get('model_name', 'unknown'),
            'max_seq_length': self.model.max_seq_length,
            'embedding_dimension': self.model.get_sentence_embedding_dimension(),
            'device': str(self.model.device)
        }