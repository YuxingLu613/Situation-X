/**
 * Voice Mode Handler for Situation X Game
 * Connects to local WebSocket proxy that communicates with OpenAI Realtime API
 */

class VoiceMode {
    constructor(sessionId) {
        this.sessionId = sessionId;
        this.ws = null;
        this.audioContext = null;
        this.mediaStream = null;
        this.audioProcessor = null;
        this.audioSource = null;
        this.isConnected = false;
        this.isTalking = false;

        // Audio playback queue
        this.audioQueue = [];
        this.isPlaying = false;

        // Track question/answer pairs for history
        this.pendingQuestion = null;
    }

    async initialize() {
        try {
            // Request microphone permission
            this.mediaStream = await navigator.mediaDevices.getUserMedia({
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true
                }
            });

            // Create audio context
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)({
                sampleRate: 24000
            });

            return true;
        } catch (error) {
            console.error('Failed to initialize voice mode:', error);
            alert('Please allow microphone access to use voice mode.');
            return false;
        }
    }

    async connect() {
        if (this.isConnected) return;

        try {
            // Fetch ephemeral session token from backend
            console.log('🔑 Getting ephemeral token...');
            const configResponse = await fetch('/api/voice/config');
            if (!configResponse.ok) {
                const error = await configResponse.json();
                throw new Error(error.error || 'Failed to get voice configuration');
            }
            const config = await configResponse.json();
            console.log('📦 Full config response:', config);

            const clientSecret = config.client_secret;

            if (!clientSecret) {
                throw new Error('No client secret received');
            }

            console.log('✅ Got ephemeral token');

            // Check if OpenAI provided a specific WebSocket URL
            const wsUrl = config.ws_url || `wss://api.openai.com/v1/realtime?model=gpt-4o-realtime-preview-2024-12-17`;
            console.log('🔗 Connecting to:', wsUrl);

            // For ephemeral tokens, we encode the client secret in the URL
            const authUrl = wsUrl.includes('?')
                ? `${wsUrl}&authorization=${encodeURIComponent('Bearer ' + clientSecret)}`
                : `${wsUrl}?authorization=${encodeURIComponent('Bearer ' + clientSecret)}`;

            console.log('🔐 Auth URL constructed');

            // Create WebSocket connection
            this.ws = new WebSocket(authUrl);

            this.ws.onopen = async () => {
                console.log('🔌 WebSocket opened');

                // Configure session (no authorization needed here, it's already authenticated)
                this.ws.send(JSON.stringify({
                    type: 'session.update',
                    session: {
                        modalities: ['text', 'audio'],
                        voice: 'alloy',
                        input_audio_format: 'pcm16',
                        output_audio_format: 'pcm16',
                        input_audio_transcription: {
                            model: 'whisper-1'
                        },
                        turn_detection: {
                            type: 'server_vad',
                            threshold: 0.5,
                            prefix_padding_ms: 300,
                            silence_duration_ms: 500
                        }
                    }
                }));

                this.isConnected = true;
                this.updateStatus('Connected - Ready!');
                console.log('✅ Connected to OpenAI Realtime API');
            };

            this.ws.onmessage = async (event) => {
                const data = JSON.parse(event.data);
                await this.handleServerMessage(data);
            };

            this.ws.onerror = (error) => {
                console.error('❌ WebSocket error:', error);
                this.updateStatus('Connection error');
            };

            this.ws.onclose = (event) => {
                console.log('🔌 Disconnected from OpenAI', {
                    code: event.code,
                    reason: event.reason
                });
                this.isConnected = false;
                this.updateStatus('Disconnected');

                if (event.code === 1008) {
                    alert('Voice authentication failed. Please check your OpenAI API key.');
                } else if (event.code !== 1000) {
                    console.error(`❌ Connection closed with error: ${event.code} - ${event.reason}`);
                }
            };

        } catch (error) {
            console.error('Failed to connect to OpenAI:', error);
            alert(`Failed to initialize voice mode: ${error.message}`);
            throw error;
        }
    }

    async handleServerMessage(data) {
        const type = data.type;
        console.log('📨 Voice event:', type);

        switch (type) {
            case 'error':
                console.error('❌ Server error:', data.error);
                const errorMsg = typeof data.error === 'object' ? JSON.stringify(data.error) : data.error;
                alert(`Voice error: ${errorMsg}`);
                break;

            case 'session.created':
            case 'session.updated':
                console.log('✅ Session configured');
                break;

            case 'input_audio_buffer.speech_started':
                console.log('🎤 User started speaking');
                this.updateStatus('Listening...');
                break;

            case 'input_audio_buffer.speech_stopped':
                console.log('🛑 User stopped speaking');
                this.updateStatus('Processing...');
                break;

            case 'conversation.item.input_audio_transcription.completed':
                // User's speech was transcribed
                console.log('📝 User transcript:', data.transcript);
                if (data.transcript) {
                    this.pendingQuestion = data.transcript;
                }
                break;

            case 'response.audio.delta':
                // Received audio chunk from AI - play it
                const audioData = this.base64ToArrayBuffer(data.delta);
                this.queueAudio(audioData);
                this.updateStatus('AI speaking...');
                break;

            case 'response.audio_transcript.done':
                // Complete AI response transcript
                console.log('📝 AI transcript:', data.transcript);
                if (data.transcript && this.pendingQuestion) {
                    this.addToHistory(this.pendingQuestion, data.transcript);
                    this.pendingQuestion = null;
                }
                break;

            case 'response.done':
                console.log('✅ Response complete');
                this.updateStatus('Your turn');
                break;

            default:
                console.log('ℹ️ Event:', type);
        }
    }

    async startTalking() {
        if (!this.isConnected || this.isTalking) return;

        this.isTalking = true;
        const button = document.getElementById('voice-talk-button');
        const text = document.getElementById('voice-talk-text');
        const icon = document.getElementById('voice-talk-icon');

        if (button) button.classList.add('talking');
        if (text) text.textContent = 'Listening...';
        if (icon) icon.textContent = '🎙️';

        this.updateStatus('Speak now...');

        try {
            // Create media stream source
            const source = this.audioContext.createMediaStreamSource(this.mediaStream);

            // Create processor for audio chunks
            const processor = this.audioContext.createScriptProcessor(4096, 1, 1);

            processor.onaudioprocess = (e) => {
                if (!this.isTalking) return;

                const inputData = e.inputBuffer.getChannelData(0);

                // Convert Float32Array to Int16Array (PCM16)
                const pcm16 = new Int16Array(inputData.length);
                for (let i = 0; i < inputData.length; i++) {
                    const s = Math.max(-1, Math.min(1, inputData[i]));
                    pcm16[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
                }

                // Send to server as binary
                if (this.ws && this.ws.readyState === WebSocket.OPEN) {
                    this.ws.send(pcm16.buffer);
                }
            };

            source.connect(processor);
            processor.connect(this.audioContext.destination);

            this.audioProcessor = processor;
            this.audioSource = source;

        } catch (error) {
            console.error('Error starting audio capture:', error);
            this.stopTalking();
        }
    }

    stopTalking() {
        if (!this.isTalking) return;

        this.isTalking = false;
        const button = document.getElementById('voice-talk-button');
        const text = document.getElementById('voice-talk-text');
        const icon = document.getElementById('voice-talk-icon');

        if (button) button.classList.remove('talking');
        if (text) text.textContent = 'Hold to Speak';
        if (icon) icon.textContent = '🎤';

        // Clean up audio nodes
        if (this.audioProcessor) {
            this.audioProcessor.disconnect();
            this.audioProcessor = null;
        }
        if (this.audioSource) {
            this.audioSource.disconnect();
            this.audioSource = null;
        }

        // Send commit event to finalize audio
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
            this.ws.send(JSON.stringify({
                type: 'input_audio_buffer.commit'
            }));

            // Request response from AI
            this.ws.send(JSON.stringify({
                type: 'response.create'
            }));
        }

        this.updateStatus('Processing...');
    }

    queueAudio(audioData) {
        this.audioQueue.push(audioData);
        if (!this.isPlaying) {
            this.playNextAudio();
        }
    }

    async playNextAudio() {
        if (this.audioQueue.length === 0) {
            this.isPlaying = false;
            return;
        }

        this.isPlaying = true;
        const audioData = this.audioQueue.shift();

        try {
            // PCM16 data needs to be converted to Float32 for Web Audio API
            const int16Array = new Int16Array(audioData);
            const float32Array = new Float32Array(int16Array.length);

            // Convert Int16 to Float32
            for (let i = 0; i < int16Array.length; i++) {
                float32Array[i] = int16Array[i] / 32768.0;
            }

            // Create audio buffer
            const audioBuffer = this.audioContext.createBuffer(1, float32Array.length, 24000);
            audioBuffer.getChannelData(0).set(float32Array);

            const source = this.audioContext.createBufferSource();
            source.buffer = audioBuffer;
            source.connect(this.audioContext.destination);

            source.onended = () => {
                this.playNextAudio();
            };

            source.start(0);

        } catch (error) {
            console.error('Error playing audio:', error);
            this.playNextAudio(); // Continue to next chunk
        }
    }

    updateStatus(text) {
        console.log(`🔊 Status: ${text}`);
    }

    addToHistory(question, answer) {
        // Add to main question history
        const historyContainer = document.getElementById('question-history');
        if (!historyContainer) return;

        const historyItem = document.createElement('div');
        historyItem.className = 'question-item';

        const questionDiv = document.createElement('div');
        questionDiv.innerHTML = `<strong>Q:</strong> ${question}`;

        const answerDiv = document.createElement('div');
        answerDiv.style.marginTop = '0.5rem';

        // Determine answer class based on response
        const lowerText = answer.toLowerCase().trim();
        let answerClass = 'answer-irrelevant';
        if (lowerText === 'yes') {
            answerClass = 'answer-yes';
        } else if (lowerText === 'no') {
            answerClass = 'answer-no';
        }

        answerDiv.innerHTML = `<strong>A:</strong> <span class="${answerClass}">${answer}</span> <em style="color: var(--text-dim); font-size: 0.85rem;">(voice)</em>`;

        historyItem.appendChild(questionDiv);
        historyItem.appendChild(answerDiv);
        historyContainer.appendChild(historyItem);

        // Scroll to bottom
        historyContainer.scrollTop = historyContainer.scrollHeight;
    }

    base64ToArrayBuffer(base64) {
        const binaryString = atob(base64);
        const bytes = new Uint8Array(binaryString.length);
        for (let i = 0; i < binaryString.length; i++) {
            bytes[i] = binaryString.charCodeAt(i);
        }
        return bytes.buffer;
    }

    async disconnect() {
        if (this.ws) {
            this.ws.close();
            this.ws = null;
        }

        if (this.mediaStream) {
            this.mediaStream.getTracks().forEach(track => track.stop());
            this.mediaStream = null;
        }

        if (this.audioContext) {
            await this.audioContext.close();
            this.audioContext = null;
        }

        this.isConnected = false;
    }
}

// Export for use in main game.js
window.VoiceMode = VoiceMode;
