from groq import Groq
import logging

logger = logging.getLogger(__name__)

class LLMService:
    def __init__(self, api_key, model_name='llama-3.3-70b-versatile', temperature=0.7, max_tokens=1000):
        try:
            if not api_key:
                raise ValueError("GROQ_API_KEY is required")
            
            self.client = Groq(api_key=api_key)
            self.model_name = model_name
            self.temperature = temperature
            self.max_tokens = max_tokens
            
            logger.info(f"✓ Groq LLM service initialized with model: {model_name}")
        except Exception as e:
            logger.error(f"Groq initialization failed: {str(e)}")
            raise
    
    def generate_answer(self, prompt, temperature=None, max_tokens=None, timeout=30):
        try:
            if not prompt or prompt.strip() == '':
                raise ValueError("Prompt cannot be empty")
            
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature or self.temperature,
                max_tokens=max_tokens or self.max_tokens,
                timeout=timeout
            )
            
            answer = response.choices[0].message.content
            
            if not answer:
                raise ValueError("Empty response from LLM")
            
            return answer
            
        except Exception as e:
            logger.error(f"LLM generation error: {str(e)}")
            raise
    
    def generate_streaming(self, prompt, temperature=None, max_tokens=None):
        try:
            if not prompt or prompt.strip() == '':
                raise ValueError("Prompt cannot be empty")
            
            stream = self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature or self.temperature,
                max_tokens=max_tokens or self.max_tokens,
                stream=True
            )
            
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
                    
        except Exception as e:
            logger.error(f"LLM streaming error: {str(e)}")
            raise
    
    def get_model_info(self):
        return {
            'model_name': self.model_name,
            'temperature': self.temperature,
            'max_tokens': self.max_tokens
        }