from flask import Flask, request, jsonify, send_file, render_template
from flask_cors import CORS
import logging
from io import BytesIO
import os
from werkzeug.utils import secure_filename

from config import Config
from services import EmbeddingService, VectorDBService, LLMService, OCRService, TTSService
from utils import (
    validate_text_input,
    validate_image_file,
    validate_top_k,
    clean_text,
    format_response,
    handle_error,
    get_file_size_mb
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

app.config['MAX_CONTENT_LENGTH'] = Config.MAX_CONTENT_LENGTH
app.config['SECRET_KEY'] = os.urandom(24)

embedding_service = None
vector_db_service = None
llm_service = None
ocr_service = None
tts_service = None

def initialize_services():
    """Initialize all services"""
    global embedding_service, vector_db_service, llm_service, ocr_service, tts_service
    
    try:
        logger.info("=" * 60)
        logger.info("Initializing RAG System Services...")
        logger.info("=" * 60)
        
        embedding_service = EmbeddingService(Config.MODEL_NAME)
        
        vector_db_service = VectorDBService(
            db_path=Config.CHROMA_DB_PATH,
            collection_name='video_chunks'
        )
        
        llm_service = LLMService(
            api_key=Config.GROQ_API_KEY,
            model_name=Config.LLM_MODEL,
            temperature=Config.LLM_TEMPERATURE,
            max_tokens=Config.LLM_MAX_TOKENS
        )
        
        ocr_service = OCRService(api_key=Config.OCR_SPACE_API_KEY)
        
        tts_service = TTSService(language='en', slow=False)
        
        logger.info("=" * 60)
        logger.info("✓ All services initialized successfully")
        logger.info("=" * 60)
        
        return True
    
    except Exception as e:
        logger.error(f"Service initialization failed: {str(e)}", exc_info=True)
        return False

@app.before_request
def check_services():
    """Check if services are initialized before processing requests"""
    if request.endpoint and request.endpoint.startswith('api_'):
        if not embedding_service:
            logger.warning("Services not initialized, attempting initialization...")
            if not initialize_services():
                return jsonify(format_response(
                    success=False,
                    error="Service initialization failed"
                )), 500

@app.route('/')
def index():
    """Render main page"""
    try:
        return render_template('index.html')
    except Exception as e:
        logger.error(f"Error rendering index: {str(e)}")
        return "Error loading application", 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        if not vector_db_service:
            return jsonify({
                'status': 'unhealthy',
                'error': 'Services not initialized'
            }), 500
        
        health_info = vector_db_service.health_check()
        
        return jsonify({
            'status': health_info['status'],
            'collection_count': health_info['count'],
            'services': {
                'embeddings': embedding_service is not None,
                'vector_db': vector_db_service is not None,
                'llm': llm_service is not None,
                'ocr': ocr_service is not None,
                'tts': tts_service is not None
            },
            'collection': health_info.get('collection', 'unknown')
        })
    
    except Exception as e:
        logger.error(f"Health check error: {str(e)}")
        return jsonify({
            'status': 'unhealthy',
            'error': str(e)
        }), 500

@app.route('/api/query', methods=['POST'])
def api_query_text():
    """Text query endpoint"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify(format_response(
                success=False,
                error="No JSON data provided"
            )), 400
        
        query = data.get('query', '').strip()
        top_k = data.get('top_k', Config.TOP_K)
        
        is_valid, error = validate_text_input(query)
        if not is_valid:
            return jsonify(format_response(success=False, error=error)), 400
        
        is_valid_k, error_k, top_k = validate_top_k(top_k)
        if not is_valid_k:
            logger.warning(f"Invalid top_k: {error_k}, using default: {top_k}")
        
        logger.info(f"Processing text query: {query[:50]}... (top_k={top_k})")
        
        query_embedding = embedding_service.encode(query)
        results = vector_db_service.search(query_embedding, top_k)
        
        if not results['documents'][0]:
            return jsonify(format_response(
                success=True,
                data={'answer': 'No relevant information found in the knowledge base.'},
                message="No results found"
            ))
        
        context = "\n\n".join(results['documents'][0])
        
        prompt = f"""You are a helpful AI assistant answering questions about video content.

Video Content:
{context}

Question: {query}

Instructions:
- Use information from the video content when available
- If the video mentions related concepts, use them to explain the topic
- Combine the video content with your general knowledge to provide precise answers
- Do not add extra information only dependent on the text
- Be positive and constructive - focus on what you CAN explain
- If the exact term isn't defined in the video but related concepts are mentioned, explain the concept using both the video context and general knowledge in less manner
- Never say "the video doesn't cover this" - instead, provide relevant information from the video
- Explain in topic five to six lines and use bullet points if needed to make it easier to read
- For all questions, try to use text from the videos as much as possible
- Give me answer only one time and do not repeat the answer in different ways
- It should handle all type of questions and give me similar answers for all asked answer
- If the video text is not present so explain the concept in precise
- Always provide informative results

Provide a clear and helpful answer:"""
        
        answer = llm_service.generate_answer(prompt)
        
        logger.info(f"Query successful: {len(answer)} characters generated")
        
        return jsonify(format_response(
            success=True,
            data={
                'answer': answer,
                'chunks_used': len(results['documents'][0])
            },
            message="Query processed successfully"
        ))
    
    except Exception as e:
        logger.error(f"Query error: {str(e)}", exc_info=True)
        return jsonify(handle_error(e, "Query processing")), 500

@app.route('/api/ocr', methods=['POST'])
def api_ocr_extract():
    """OCR extraction endpoint"""
    try:
        if 'image' not in request.files:
            return jsonify(format_response(
                success=False,
                error="No image file provided"
            )), 400
        
        image_file = request.files['image']
        
        is_valid, error = validate_image_file(image_file)
        if not is_valid:
            return jsonify(format_response(success=False, error=error)), 400
        
        filename = secure_filename(image_file.filename)
        logger.info(f"Processing OCR for image: {filename}")
        
        image_bytes = image_file.read()
        file_size = get_file_size_mb(len(image_bytes))
        
        logger.info(f"Image size: {file_size} MB")
        
        extracted_text = ocr_service.extract_text(image_bytes)
        
        logger.info(f"OCR successful: {len(extracted_text)} characters extracted")
        
        return jsonify(format_response(
            success=True,
            data={'extracted_text': extracted_text},
            message="OCR completed successfully"
        ))
    
    except Exception as e:
        logger.error(f"OCR error: {str(e)}", exc_info=True)
        return jsonify(handle_error(e, "OCR processing")), 500

@app.route('/api/image-query', methods=['POST'])
def api_image_query():
    """Image query with OCR and RAG endpoint"""
    try:
        if 'image' not in request.files:
            return jsonify(format_response(
                success=False,
                error="No image file provided"
            )), 400
        
        image_file = request.files['image']
        
        is_valid, error = validate_image_file(image_file)
        if not is_valid:
            return jsonify(format_response(success=False, error=error)), 400
        
        query = request.form.get('query', '').strip()
        top_k = int(request.form.get('top_k', Config.TOP_K))
        
        is_valid_k, error_k, top_k = validate_top_k(top_k)
        if not is_valid_k:
            logger.warning(f"Invalid top_k: {error_k}, using: {top_k}")
        
        filename = secure_filename(image_file.filename)
        logger.info(f"Processing image query: {filename}, query: '{query}'")
        
        image_bytes = image_file.read()
        
        extracted_text = ocr_service.extract_text(image_bytes)
        
        if extracted_text.startswith("Error") or extracted_text == "No text found in image":
            return jsonify(format_response(
                success=True,
                data={
                    'extracted_text': extracted_text,
                    'answer': extracted_text,
                    'video_context': '',
                    'chunks_used': 0
                },
                message="OCR completed but no text found"
            ))
        
        search_query = f"{extracted_text} {query}" if query else extracted_text
        query_embedding = embedding_service.encode(search_query)
        results = vector_db_service.search(query_embedding, top_k)
        
        video_context = "\n\n".join(results['documents'][0]) if results['documents'][0] else ""
        
        prompt = f"""You are a helpful AI assistant that combines information from multiple sources.

TEXT EXTRACTED FROM IMAGE (via OCR):
{extracted_text}

RELATED CONTENT FROM VIDEO DATABASE:
{video_context if video_context else "No related video content found."}

USER QUESTION: {query if query else "Explain what's in the image and provide relevant information."}

INSTRUCTIONS:
- Analyze the text extracted from the image
- Use the related video content to provide additional context
- Answer the user's question in a precise manner
- Be clear, detailed, and helpful
- If the image contains code, explain it step by step
- If there's related information in the video database, mention it
- Combine all sources naturally in your response
- Explain in 3-4 lines and use bullet points if needed
- For all questions, try to use text from the videos as much as possible
- Give answer only one time and do not repeat in different ways
- If video text is not present, explain the concept precisely

Provide a comprehensive answer:"""
        
        answer = llm_service.generate_answer(prompt)
        
        logger.info(f"Image query successful: {len(answer)} characters generated")
        
        return jsonify(format_response(
            success=True,
            data={
                'extracted_text': extracted_text,
                'answer': answer,
                'video_context': video_context,
                'chunks_used': len(results['documents'][0]) if results['documents'][0] else 0
            },
            message="Image query processed successfully"
        ))
    
    except Exception as e:
        logger.error(f"Image query error: {str(e)}", exc_info=True)
        return jsonify(handle_error(e, "Image query processing")), 500

@app.route('/api/tts', methods=['POST'])
def api_text_to_speech():
    """Text-to-speech endpoint"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify(format_response(
                success=False,
                error="No JSON data provided"
            )), 400
        
        text = data.get('text', '').strip()
        
        if not text:
            return jsonify(format_response(
                success=False,
                error="Text is required"
            )), 400
        
        logger.info(f"Generating TTS for text: {text[:50]}...")
        
        audio_bytes = tts_service.generate_audio(text)
        
        logger.info(f"TTS successful: {len(audio_bytes)} bytes generated")
        
        return send_file(
            BytesIO(audio_bytes),
            mimetype='audio/mpeg',
            as_attachment=True,
            download_name='audio.mp3'
        )
    
    except Exception as e:
        logger.error(f"TTS error: {str(e)}", exc_info=True)
        return jsonify(handle_error(e, "Text-to-speech")), 500

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    logger.warning(f"404 error: {request.url}")
    return jsonify(format_response(
        success=False,
        error="Endpoint not found"
    )), 404

@app.errorhandler(413)
def request_entity_too_large(error):
    """Handle file too large errors"""
    logger.warning(f"413 error: File too large")
    return jsonify(format_response(
        success=False,
        error=f"File too large. Maximum size: {Config.MAX_CONTENT_LENGTH / (1024*1024)} MB"
    )), 413

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    logger.error(f"500 error: {str(error)}", exc_info=True)
    return jsonify(format_response(
        success=False,
        error="Internal server error"
    )), 500

@app.errorhandler(Exception)
def handle_exception(error):
    """Handle uncaught exceptions"""
    logger.error(f"Uncaught exception: {str(error)}", exc_info=True)
    return jsonify(format_response(
        success=False,
        error="An unexpected error occurred"
    )), 500

@app.after_request
def after_request(response):
    """Add headers to response"""
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response

if __name__ == '__main__':
    if not os.path.exists('logs'):
        os.makedirs('logs')
    
    if initialize_services():
        logger.info("=" * 60)
        logger.info(f"Starting Flask server on {Config.HOST}:{Config.PORT}")
        logger.info(f"Debug mode: {Config.DEBUG}")
        logger.info("=" * 60)
        
        app.run(
            host=Config.HOST,
            port=Config.PORT,
            debug=Config.DEBUG
        )
    else:
        logger.error("Failed to start server - service initialization failed")
        exit(1)