const API_BASE_URL = window.location.origin;

const API = {
    async healthCheck() {
        try {
            const response = await fetch(`${API_BASE_URL}/health`, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json'
                }
            });

            if (!response.ok) {
                throw new Error(`Health check failed: ${response.status}`);
            }

            return await response.json();
        } catch (error) {
            console.error('Health check error:', error);
            throw error;
        }
    },

    async queryText(query, topK = 5) {
        try {
            if (!query || query.trim() === '') {
                throw new Error('Query cannot be empty');
            }

            const response = await fetch(`${API_BASE_URL}/api/query`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    query: query.trim(),
                    top_k: topK
                })
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.error || `Request failed: ${response.status}`);
            }

            return await response.json();
        } catch (error) {
            console.error('Query text error:', error);
            throw error;
        }
    },

    async extractOCR(imageFile) {
        try {
            if (!imageFile) {
                throw new Error('Image file is required');
            }

            const formData = new FormData();
            formData.append('image', imageFile);

            const response = await fetch(`${API_BASE_URL}/api/ocr`, {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.error || `OCR failed: ${response.status}`);
            }

            return await response.json();
        } catch (error) {
            console.error('OCR extraction error:', error);
            throw error;
        }
    },

    async imageQuery(imageFile, query = '', topK = 5) {
        try {
            if (!imageFile) {
                throw new Error('Image file is required');
            }

            const formData = new FormData();
            formData.append('image', imageFile);
            formData.append('query', query.trim());
            formData.append('top_k', topK.toString());

            const response = await fetch(`${API_BASE_URL}/api/image-query`, {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.error || `Image query failed: ${response.status}`);
            }

            return await response.json();
        } catch (error) {
            console.error('Image query error:', error);
            throw error;
        }
    },

    async textToSpeech(text) {
        try {
            if (!text || text.trim() === '') {
                throw new Error('Text cannot be empty');
            }

            const response = await fetch(`${API_BASE_URL}/api/tts`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    text: text.trim()
                })
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.error || `TTS failed: ${response.status}`);
            }

            return await response.blob();
        } catch (error) {
            console.error('Text-to-speech error:', error);
            throw error;
        }
    },

    isOnline() {
        return navigator.onLine;
    },

    async checkConnection() {
        try {
            const health = await this.healthCheck();
            return health.status === 'healthy';
        } catch (error) {
            return false;
        }
    }
};

window.addEventListener('online', () => {
    console.log('Connection restored');
});

window.addEventListener('offline', () => {
    console.log('Connection lost');
});

export default API;