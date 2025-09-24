const { GoogleGenerativeAI } = require('@google/generative-ai');
require('dotenv').config();

class GeminiChat {
    constructor() {
        this.apiKey = process.env.GEMINI_API_KEY;
        if (this.apiKey) {
            this.genAI = new GoogleGenerativeAI(this.apiKey);
            this.model = this.genAI.getGenerativeModel({ model: 'gemini-2.0-flash' });
        } else {
            this.model = null;
            console.warn('Warning: GEMINI_API_KEY not found in environment variables');
        }
        
        // Fallback responses when API key is not available
        this.fallbackResponses = [
            "This scheme provides **financial support** to students.",
            "You can apply *online* at the **official portal**.",
            "This scheme is designed to help farmers increase **productivity**.",
            "Please visit your nearest government office for more details.",
            "The application deadline is typically at the end of each quarter.",
            "Documents required include Aadhar card, income certificate, and bank details."
        ];
    }

    async generateResponse(userMessage) {
        try {
            if (!userMessage.trim()) {
                throw new Error('Message cannot be empty');
            }

            if (this.model === null) {
                // Return fallback response
                const randomIndex = Math.floor(Math.random() * this.fallbackResponses.length);
                return this.fallbackResponses[randomIndex];
            }

            // Create a context-aware prompt for government schemes
            const contextPrompt = `You are LokSeva AI, an intelligent assistant that helps Indian citizens discover and understand government schemes, policies, and initiatives. 

User question: ${userMessage}

Please provide a helpful, accurate response about government schemes, policies, or benefits. If the question is not related to government schemes, gently redirect the conversation back to government-related topics while still being helpful.`;

            const result = await this.model.generateContent(contextPrompt);
            const response = await result.response;
            return response.text();

        } catch (error) {
            console.error('Error generating response:', error);
            return "I'm having trouble connecting to my knowledge base right now. Please try again in a moment, or visit your nearest government office for assistance.";
        }
    }
}

module.exports = GeminiChat;