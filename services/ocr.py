import ocrspace
import tempfile
import os
import logging

logger = logging.getLogger(__name__)

class OCRService:
    def __init__(self, api_key, ocr_engine=2):
        try:
            if not api_key:
                raise ValueError("OCR_SPACE_API_KEY is required")
            
            self.api = ocrspace.API(api_key=api_key)
            self.ocr_engine = ocr_engine
            
            logger.info(f"✓ OCR service initialized with engine: {ocr_engine}")
        except Exception as e:
            logger.error(f"OCR initialization failed: {str(e)}")
            raise
    
    def extract_text(self, image_bytes, language='eng', detect_orientation=True):
        tmp_path = None
        try:
            if not image_bytes or len(image_bytes) == 0:
                raise ValueError("Image bytes cannot be empty")
            
            with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp:
                tmp.write(image_bytes)
                tmp_path = tmp.name
            
            extracted_text = self.api.ocr_file(tmp_path)
            
            if tmp_path and os.path.exists(tmp_path):
                os.remove(tmp_path)
            
            if not extracted_text or len(extracted_text.strip()) == 0:
                return "No text found in image"
            
            logger.info(f"✓ OCR extracted {len(extracted_text)} characters")
            return extracted_text.strip()
        
        except Exception as e:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except:
                    pass
            logger.error(f"OCR extraction error: {str(e)}")
            raise
    
    def extract_text_from_url(self, image_url):
        try:
            if not image_url or image_url.strip() == '':
                raise ValueError("Image URL cannot be empty")
            
            extracted_text = self.api.ocr_url(image_url)
            
            if not extracted_text or len(extracted_text.strip()) == 0:
                return "No text found in image"
            
            logger.info(f"✓ OCR extracted {len(extracted_text)} characters from URL")
            return extracted_text.strip()
        
        except Exception as e:
            logger.error(f"OCR URL extraction error: {str(e)}")
            raise
    
    def get_service_info(self):
        return {
            'ocr_engine': self.ocr_engine,
            'supported_formats': ['jpg', 'jpeg', 'png', 'gif', 'webp', 'bmp']
        }