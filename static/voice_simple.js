/**
 * Simple Voice Mode Handler using OpenAI APIs
 * Uses Whisper for speech-to-text and regular game flow
 */

class SimpleVoiceMode {
    constructor(sessionId) {
        this.sessionId = sessionId;
        this.mediaRecorder = null;
        this.audioChunks = [];
        this.isRecording = false;
        this.audioContext = null;
    }

    async initialize() {
        try {
            // Request microphone permission
            const stream = await navigator.mediaDevices.getUserMedia({
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true
                }
            });

            // Create MediaRecorder
            this.mediaRecorder = new MediaRecorder(stream);

            this.mediaRecorder.ondataavailable = (event) => {
                if (event.data.size > 0) {
                    this.audioChunks.push(event.data);
                }
            };

            this.mediaRecorder.onstop = async () => {
                await this.processRecording();
            };

            console.log('✅ Voice mode initialized');
            return true;
        } catch (error) {
            console.error('Failed to initialize voice mode:', error);
            alert('Please allow microphone access to use voice mode.');
            return false;
        }
    }

    startRecording() {
        if (!this.mediaRecorder || this.isRecording) return;

        this.audioChunks = [];
        this.mediaRecorder.start();
        this.isRecording = true;

        const button = document.getElementById('voice-talk-button');
        const text = document.getElementById('voice-talk-text');
        const icon = document.getElementById('voice-talk-icon');

        if (button) button.classList.add('talking');
        if (text) text.textContent = 'Recording...';
        if (icon) icon.textContent = '🔴';

        console.log('🎤 Started recording');
    }

    stopRecording() {
        if (!this.mediaRecorder || !this.isRecording) return;

        this.mediaRecorder.stop();
        this.isRecording = false;

        const button = document.getElementById('voice-talk-button');
        const text = document.getElementById('voice-talk-text');
        const icon = document.getElementById('voice-talk-icon');

        if (button) button.classList.remove('talking');
        if (text) text.textContent = 'Processing...';
        if (icon) icon.textContent = '⏳';

        console.log('🛑 Stopped recording');
    }

    async processRecording() {
        try {
            // Create audio blob
            const audioBlob = new Blob(this.audioChunks, { type: 'audio/webm' });
            console.log('📦 Audio blob size:', audioBlob.size);

            // Send to backend for transcription
            const formData = new FormData();
            formData.append('audio', audioBlob, 'recording.webm');

            const transcribeResponse = await fetch('/api/voice/transcribe', {
                method: 'POST',
                body: formData
            });

            if (!transcribeResponse.ok) {
                throw new Error('Transcription failed');
            }

            const transcribeData = await transcribeResponse.json();
            const question = transcribeData.text;

            console.log('📝 Transcribed:', question);

            // Display the question in the input field
            const questionInput = document.getElementById('question-input');
            if (questionInput) {
                questionInput.value = question;
            }

            // Add to history immediately
            this.addQuestionToHistory(question, '...');

            // Send the question to the game
            const gameResponse = await fetch('/api/game/question', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ question })
            });

            if (!gameResponse.ok) {
                throw new Error('Failed to get answer');
            }

            const gameData = await gameResponse.json();
            const answer = gameData.answer;

            console.log('💬 Answer:', answer);

            // Update the history with the answer
            this.updateLastAnswer(answer);

            // Speak the answer using TTS
            await this.speakAnswer(answer);

            // Reset button
            const button = document.getElementById('voice-talk-button');
            const text = document.getElementById('voice-talk-text');
            const icon = document.getElementById('voice-talk-icon');

            if (text) text.textContent = 'Hold to Speak';
            if (icon) icon.textContent = '🎤';

        } catch (error) {
            console.error('❌ Error processing recording:', error);
            alert(`Voice error: ${error.message}`);

            const button = document.getElementById('voice-talk-button');
            const text = document.getElementById('voice-talk-text');
            const icon = document.getElementById('voice-talk-icon');

            if (text) text.textContent = 'Hold to Speak';
            if (icon) icon.textContent = '🎤';
        }
    }

    addQuestionToHistory(question, answer) {
        const historyContainer = document.getElementById('question-history');
        if (!historyContainer) return;

        const historyItem = document.createElement('div');
        historyItem.className = 'question-item voice-question';
        historyItem.id = 'voice-question-pending';

        const questionDiv = document.createElement('div');
        questionDiv.innerHTML = `<strong>Q:</strong> ${question} <em style="color: var(--text-dim); font-size: 0.85rem;">(voice)</em>`;

        const answerDiv = document.createElement('div');
        answerDiv.style.marginTop = '0.5rem';
        answerDiv.innerHTML = `<strong>A:</strong> <span class="answer-pending">${answer}</span>`;

        historyItem.appendChild(questionDiv);
        historyItem.appendChild(answerDiv);
        historyContainer.appendChild(historyItem);

        // Scroll to bottom
        historyContainer.scrollTop = historyContainer.scrollHeight;
    }

    updateLastAnswer(answer) {
        const pendingQuestion = document.getElementById('voice-question-pending');
        if (!pendingQuestion) return;

        const answerSpan = pendingQuestion.querySelector('.answer-pending');
        if (!answerSpan) return;

        // Determine answer class
        const lowerText = answer.toLowerCase().trim();
        let answerClass = 'answer-irrelevant';
        if (lowerText === 'yes') {
            answerClass = 'answer-yes';
        } else if (lowerText === 'no') {
            answerClass = 'answer-no';
        }

        answerSpan.className = answerClass;
        answerSpan.textContent = answer;

        pendingQuestion.removeAttribute('id');
    }

    async speakAnswer(text) {
        try {
            const ttsResponse = await fetch('/api/tts/generate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ text })
            });

            if (!ttsResponse.ok) {
                console.warn('TTS failed, answer shown as text only');
                return;
            }

            const audioBlob = await ttsResponse.blob();
            const audioUrl = URL.createObjectURL(audioBlob);
            const audio = new Audio(audioUrl);

            await audio.play();
            console.log('🔊 Playing answer audio');

        } catch (error) {
            console.warn('TTS playback failed:', error);
            // Silent fail - the text answer is already shown
        }
    }

    disconnect() {
        if (this.mediaRecorder && this.mediaRecorder.stream) {
            this.mediaRecorder.stream.getTracks().forEach(track => track.stop());
        }
        this.mediaRecorder = null;
        this.isRecording = false;
    }
}

// Export for use in main game.js
window.SimpleVoiceMode = SimpleVoiceMode;
