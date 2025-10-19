class TurtleSoupGame {
    constructor() {
        this.currentSession = null;
        this.timer = null;
        this.startTime = null;
        this.allScenariosEn = [];
        this.allScenariosZh = [];
        this.currentLang = 'en';
        this.currentFilter = 'all';
        this.audioPlayer = null;
        this.isPlaying = false;
        this.currentStoryText = '';
        this.voiceMode = null;
        this.init();
    }

    init() {
        this.loadScenarios();
        this.attachEventListeners();
    }

    async loadScenarios() {
        try {
            // Load English scenarios
            const responseEn = await fetch('/api/scenarios?language=en');
            this.allScenariosEn = await responseEn.json();
            this.displayScenarios(this.allScenariosEn, 'en');

            // Load Chinese scenarios
            const responseZh = await fetch('/api/scenarios?language=zh');
            this.allScenariosZh = await responseZh.json();
            this.displayScenarios(this.allScenariosZh, 'zh');
        } catch (error) {
            console.error('Failed to load scenarios:', error);
            alert('Failed to load scenarios. Please refresh the page.');
        }
    }

    switchTab(tabName) {
        // Update tab buttons
        document.querySelectorAll('.tab-btn').forEach(btn => {
            btn.classList.toggle('active', btn.dataset.tab === tabName);
        });

        // Update tab content
        document.querySelectorAll('.tab-content').forEach(content => {
            content.classList.toggle('active', content.id === `${tabName}-tab`);
        });

        this.currentLang = tabName === 'english' ? 'en' : 'zh';
    }

    async switchMode(mode) {
        // Update mode buttons
        document.querySelectorAll('.mode-btn').forEach(btn => {
            btn.classList.toggle('active', btn.dataset.mode === mode);
        });

        // Update input sections
        document.querySelectorAll('.input-section').forEach(section => {
            section.classList.remove('active');
        });

        // Show the selected mode section
        const selectedSection = document.querySelector(`.input-section.${mode}-mode`);
        if (selectedSection) {
            selectedSection.classList.add('active');
        }

        // If switching to voice mode, initialize voice if not already done
        if (mode === 'voice' && !this.voiceMode) {
            await this.initVoiceMode();  // Properly await initialization
        }

        // If switching away from voice mode, disconnect and clean up
        if (mode === 'text' && this.voiceMode) {
            this.voiceMode.disconnect();
            this.voiceMode = null; // Clear the reference so it can be re-initialized
        }

        console.log(`Switched to ${mode} mode`);
    }

    filterScenarios(difficulty, lang) {
        this.currentFilter = difficulty;
        const scenarios = lang === 'en' ? this.allScenariosEn : this.allScenariosZh;

        if (difficulty === 'all') {
            this.displayScenarios(scenarios, lang);
        } else {
            const filtered = scenarios.filter(s => s.difficulty === difficulty);
            this.displayScenarios(filtered, lang);
        }
    }

    async getRandomScenario(lang) {
        const difficulty = document.getElementById(`random-difficulty-${lang}`).value;
        if (!difficulty) {
            alert(lang === 'en' ? 'Please select a difficulty level first!' : '请先选择难度！');
            return;
        }

        try {
            const response = await fetch(`/api/scenarios/random/${difficulty}`);
            const scenario = await response.json();

            if (scenario.error) {
                alert(lang === 'en' ? 'No scenarios found for this difficulty!' : '没有找到该难度的场景！');
                return;
            }

            this.startGame(scenario.id);
        } catch (error) {
            console.error('Failed to get random scenario:', error);
            alert(lang === 'en' ? 'Failed to get random scenario. Please try again.' : '获取随机场景失败，请重试。');
        }
    }

    async generateAIScenario(lang) {
        const difficulty = document.getElementById(`random-difficulty-${lang}`).value;
        if (!difficulty) {
            alert(lang === 'en' ? 'Please select a difficulty level first!' : '请先选择难度！');
            return;
        }

        // Show loading state
        const btn = document.getElementById(`generate-btn-${lang}`);
        const originalText = btn.textContent;
        btn.disabled = true;
        btn.textContent = lang === 'en' ? '✨ Generating...' : '✨ 生成中...';

        try {
            const response = await fetch('/api/scenarios/generate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ difficulty, language: lang })
            });

            const scenario = await response.json();

            if (scenario.error) {
                throw new Error(scenario.error);
            }

            // Add to appropriate list
            if (lang === 'en') {
                this.allScenariosEn.push(scenario);
                this.displayScenarios(this.allScenariosEn, 'en');
            } else {
                this.allScenariosZh.push(scenario);
                this.displayScenarios(this.allScenariosZh, 'zh');
            }

            // Auto-start the generated scenario
            this.startGame(scenario.id);
        } catch (error) {
            console.error('Failed to generate scenario:', error);
            alert(lang === 'en' ?
                `Failed to generate scenario: ${error.message}` :
                `生成场景失败：${error.message}`);
        } finally {
            btn.disabled = false;
            btn.textContent = originalText;
        }
    }

    displayScenarios(scenarios, lang) {
        const listElement = document.getElementById(`scenario-list-${lang}`);
        listElement.innerHTML = '';

        if (scenarios.length === 0) {
            listElement.innerHTML = `<p class="loading">${lang === 'en' ? 'No scenarios found' : '未找到场景'}</p>`;
            return;
        }

        scenarios.forEach(scenario => {
            const card = document.createElement('div');
            card.className = 'scenario-card';

            // Generate star rating display
            let starsHTML = '';
            if (scenario.rating_count > 0) {
                const avgRating = scenario.average_rating;
                const fullStars = Math.floor(avgRating);
                const hasHalfStar = avgRating % 1 >= 0.5;

                for (let i = 0; i < 5; i++) {
                    if (i < fullStars) {
                        starsHTML += '<span class="rating-star filled">★</span>';
                    } else if (i === fullStars && hasHalfStar) {
                        starsHTML += '<span class="rating-star half">★</span>';
                    } else {
                        starsHTML += '<span class="rating-star empty">☆</span>';
                    }
                }
                starsHTML = `
                    <div class="scenario-rating">
                        ${starsHTML}
                        <span class="rating-text">${avgRating.toFixed(1)} (${scenario.rating_count})</span>
                    </div>
                `;
            } else {
                starsHTML = `<div class="scenario-rating"><span class="rating-text">${lang === 'en' ? 'No ratings yet' : '暂无评分'}</span></div>`;
            }

            card.innerHTML = `
                <h3>
                    <span>${scenario.title}</span>
                    <div>
                        <span class="difficulty-badge difficulty-${scenario.difficulty}">
                            ${scenario.difficulty}
                        </span>
                        ${scenario.is_ai_generated ? `<span class="ai-badge">${lang === 'en' ? 'AI' : 'AI生成'}</span>` : ''}
                    </div>
                </h3>
                <p>${scenario.surface_story.substring(0, 120)}...</p>
                <div class="scenario-footer">
                    <small>${lang === 'en' ? 'Category' : '分类'}: ${scenario.category}</small>
                    ${starsHTML}
                </div>
            `;
            card.onclick = () => this.startGame(scenario.id);
            listElement.appendChild(card);
        });
    }

    async startGame(scenarioId) {
        // Show full-page loading overlay
        this.showLoadingOverlay();

        try {
            const response = await fetch('/api/game/start', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ scenario_id: scenarioId })
            });

            const data = await response.json();
            this.currentSession = data;

            // Switch screens
            document.getElementById('scenario-selection').classList.add('hidden');
            document.getElementById('game-play').classList.remove('hidden');

            // Display scenario
            document.getElementById('scenario-title').textContent = data.scenario.title;
            document.getElementById('scenario-story').textContent = data.scenario.surface_story;

            // Store story text for TTS
            this.currentStoryText = data.scenario.surface_story;

            // Update sidebar image with loading state
            const sidebarImage = document.querySelector('.sidebar-image');
            if (data.scenario.image_url) {
                // Show loading state while image loads
                sidebarImage.classList.add('loading');
                sidebarImage.innerHTML = `
                    <div class="image-loader">
                        <div class="spinner"></div>
                        <p>Generating image...</p>
                    </div>
                `;

                // Load the image
                const img = new Image();
                img.onload = () => {
                    // Quick fade-in for existing images
                    this.hideLoadingOverlay();
                    sidebarImage.classList.remove('loading');
                    sidebarImage.innerHTML = `<img src="${data.scenario.image_url}" alt="${data.scenario.title}" class="fade-in-quick" />`;
                };
                img.onerror = () => {
                    // Fallback if image fails to load
                    this.hideLoadingOverlay();
                    sidebarImage.classList.remove('loading');
                    sidebarImage.innerHTML = '🐢';
                };
                img.src = data.scenario.image_url;
            } else {
                // Show loading state for images being generated
                sidebarImage.classList.add('loading');
                sidebarImage.innerHTML = `
                    <div class="image-loader">
                        <div class="spinner"></div>
                        <p>Generating image...</p>
                    </div>
                `;

                // Poll for image after a delay (image generation takes time)
                setTimeout(() => this.checkForImage(data.scenario.title), 3000);
            }

            // Reset game state
            document.getElementById('question-count').textContent = '0';
            document.getElementById('hint-count').textContent = '0';
            document.getElementById('question-history').innerHTML = '';

            // Set initial score based on difficulty
            const baseScores = {
                'easy': 500,
                'medium': 1000,
                'hard': 2000
            };
            const initialScore = baseScores[data.scenario.difficulty] || 1000;

            // Start timer
            this.startTimer();
        } catch (error) {
            console.error('Failed to start game:', error);
            alert('Failed to start game. Please try again.');
        }
    }

    backToHome() {
        // Stop timer
        if (this.timer) clearInterval(this.timer);

        // Reset screens
        document.getElementById('game-play').classList.add('hidden');
        document.getElementById('scenario-selection').classList.remove('hidden');

        // Reset game state
        this.currentSession = null;
    }

    async askQuestion() {
        const input = document.getElementById('question-input');
        const question = input.value.trim();

        if (!question) return;

        input.disabled = true;
        document.getElementById('ask-button').disabled = true;

        try {
            const response = await fetch('/api/game/question', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ question })
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.error || 'Failed to ask question');
            }

            const data = await response.json();

            this.addQuestionToHistory(question, data.answer);
            document.getElementById('question-count').textContent = data.questions_asked;
            input.value = '';
        } catch (error) {
            console.error('Failed to ask question:', error);
            alert('Failed to ask question. Please try again.');
        } finally {
            input.disabled = false;
            document.getElementById('ask-button').disabled = false;
            input.focus();
        }
    }

    addQuestionToHistory(question, answer) {
        const historyDiv = document.getElementById('question-history');
        const questionDiv = document.createElement('div');
        questionDiv.className = 'question-item';

        const answerClass = `answer-${answer.toLowerCase()}`;
        questionDiv.innerHTML = `
            <strong>Q:</strong> ${question}<br>
            <strong>A:</strong> <span class="${answerClass}">${answer}</span>
        `;

        historyDiv.insertBefore(questionDiv, historyDiv.firstChild);
    }

    async getHint() {
        console.log('getHint() called');
        if (!confirm('Getting a hint will cost you 50 points. Continue?')) {
            console.log('User cancelled hint request');
            return;
        }

        try {
            console.log('Fetching hint from API...');
            const response = await fetch('/api/game/hint', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.error || 'Failed to get hint');
            }

            const data = await response.json();
            console.log('Hint received:', data);

            alert(`Hint: ${data.hint}`);

            document.getElementById('hint-count').textContent = data.hints_used;
        } catch (error) {
            console.error('Failed to get hint:', error);
            alert('Failed to get hint. Please try again.');
        }
    }

    async revealAnswer() {
        console.log('revealAnswer() called');
        if (!confirm('⚠️ This will reveal the answer and end the game. Are you sure?')) {
            console.log('User cancelled reveal request');
            return;
        }

        try {
            console.log('Fetching answer from API...');
            const response = await fetch('/api/game/reveal', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });

            console.log('Response status:', response.status);
            console.log('Response ok:', response.ok);

            if (!response.ok) {
                let errorMessage = 'Failed to reveal answer';
                try {
                    const errorData = await response.json();
                    errorMessage = errorData.error || errorMessage;
                    console.error('Error data:', errorData);
                } catch (e) {
                    console.error('Could not parse error response:', e);
                    const text = await response.text();
                    console.error('Raw error response:', text);
                }
                throw new Error(errorMessage);
            }

            const data = await response.json();
            console.log('Answer received:', data);

            // Stop timer
            if (this.timer) clearInterval(this.timer);

            // Show result modal with answer and rating
            this.showResult({
                correct: false,
                feedback: 'Answer revealed! No points awarded.',
                actual_solution: data.actual_solution,
                final_score: 0,
                scenario_id: data.scenario_id,
                show_rating: true
            });
        } catch (error) {
            console.error('Failed to reveal answer:', error);
            alert(`Failed to reveal answer: ${error.message}`);
        }
    }

    showSolutionModal() {
        document.getElementById('solution-modal').classList.remove('hidden');
        document.getElementById('solution-input').focus();
    }

    hideSolutionModal() {
        document.getElementById('solution-modal').classList.add('hidden');
        document.getElementById('solution-input').value = '';
    }

    async submitSolution() {
        const solution = document.getElementById('solution-input').value.trim();

        if (!solution) {
            alert('Please enter your solution!');
            return;
        }

        try {
            const response = await fetch('/api/game/solve', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ solution })
            });

            const data = await response.json();

            this.hideSolutionModal();
            this.showResult(data);
        } catch (error) {
            console.error('Failed to submit solution:', error);
            alert('Failed to submit solution. Please try again.');
        }
    }

    showResult(data) {
        const modal = document.getElementById('result-modal');
        const title = document.getElementById('result-title');
        const feedback = document.getElementById('result-feedback');

        if (data.correct) {
            title.textContent = '🎉 Correct!';
            title.style.color = '#4caf50';
            feedback.textContent = data.feedback;

            // Show performance rating
            if (data.performance) {
                const perfDisplay = document.getElementById('performance-display');
                const perfRating = document.getElementById('performance-rating');
                const perfDesc = document.getElementById('performance-description');

                perfDisplay.classList.remove('hidden');
                perfRating.textContent = data.performance.rating;
                perfRating.style.color = data.performance.color;
                perfDesc.textContent = data.performance.description;
            }

            // Show game stats
            if (data.stats) {
                document.getElementById('game-stats').classList.remove('hidden');
                document.getElementById('stats-questions').textContent = data.stats.questions;
                document.getElementById('stats-hints').textContent = data.stats.hints;
                document.getElementById('stats-time').textContent = data.stats.time + 'm';
            }

            // Show solution
            document.getElementById('actual-solution').classList.remove('hidden');
            document.getElementById('solution-text').textContent = data.actual_solution;

            // Show rating section
            const ratingSection = document.getElementById('rating-section');
            ratingSection.classList.remove('hidden');
            this.setupRating(data.scenario_id);

            if (this.timer) clearInterval(this.timer);
        } else {
            title.textContent = '❌ Not Quite';
            title.style.color = '#f44336';
            feedback.textContent = data.feedback;

            // Hide performance and stats for incorrect answers
            document.getElementById('performance-display').classList.add('hidden');
            document.getElementById('game-stats').classList.add('hidden');

            // Show solution if provided (for reveal feature)
            if (data.actual_solution) {
                document.getElementById('actual-solution').classList.remove('hidden');
                document.getElementById('solution-text').textContent = data.actual_solution;
            } else {
                document.getElementById('actual-solution').classList.add('hidden');
                feedback.textContent = data.feedback + ' Try again!';
            }

            // Show rating section if scenario_id provided (for reveal or when solution shown)
            if (data.show_rating && data.scenario_id) {
                const ratingSection = document.getElementById('rating-section');
                ratingSection.classList.remove('hidden');
                this.setupRating(data.scenario_id);
            } else {
                document.getElementById('rating-section').classList.add('hidden');
            }
        }

        modal.classList.remove('hidden');
    }

    setupRating(scenarioId) {
        const stars = document.querySelectorAll('.star');
        const ratingThanks = document.getElementById('rating-thanks');
        let rated = false;

        stars.forEach(star => {
            star.classList.remove('active');

            star.onclick = async () => {
                if (rated) return;

                const rating = parseInt(star.dataset.rating);

                // Highlight stars up to the clicked one
                stars.forEach((s, idx) => {
                    if (idx < rating) {
                        s.classList.add('active');
                    } else {
                        s.classList.remove('active');
                    }
                });

                // Submit rating
                try {
                    const response = await fetch(`/api/scenarios/${scenarioId}/rate`, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ rating })
                    });

                    const data = await response.json();

                    if (data.success) {
                        ratingThanks.classList.remove('hidden');
                        rated = true;
                        stars.forEach(s => s.style.cursor = 'default');
                    }
                } catch (error) {
                    console.error('Failed to submit rating:', error);
                }
            };

            // Hover effect
            star.onmouseenter = () => {
                if (rated) return;
                const rating = parseInt(star.dataset.rating);
                stars.forEach((s, idx) => {
                    if (idx < rating) {
                        s.style.color = '#d4af37';
                    }
                });
            };

            star.onmouseleave = () => {
                if (rated) return;
                stars.forEach(s => {
                    if (!s.classList.contains('active')) {
                        s.style.color = '';
                    }
                });
            };
        });
    }

    showLoadingOverlay() {
        let overlay = document.getElementById('page-loading-overlay');
        if (!overlay) {
            overlay = document.createElement('div');
            overlay.id = 'page-loading-overlay';
            overlay.className = 'page-loading-overlay';
            overlay.innerHTML = `
                <div class="loading-content">
                    <div class="big-spinner"></div>
                    <p>Loading scenario...</p>
                </div>
            `;
            document.body.appendChild(overlay);
        }
        overlay.classList.add('visible');
    }

    hideLoadingOverlay() {
        const overlay = document.getElementById('page-loading-overlay');
        if (overlay) {
            overlay.classList.remove('visible');
        }
    }

    checkForImage(scenarioTitle) {
        // This function is called when waiting for image generation
        // It just shows the loading state - the image will appear when user refreshes/restarts
        // For now, just keep the loading state
        console.log('Waiting for image generation for:', scenarioTitle);
    }

    startTimer() {
        this.startTime = Date.now();
        this.timer = setInterval(() => {
            const elapsed = Math.floor((Date.now() - this.startTime) / 1000);
            const minutes = Math.floor(elapsed / 60);
            const seconds = elapsed % 60;
            document.getElementById('game-timer').textContent =
                `${minutes}:${seconds.toString().padStart(2, '0')}`;
        }, 1000);
    }

    attachEventListeners() {
        console.log('Attaching event listeners...');

        // Game control buttons
        const askBtn = document.getElementById('ask-button');
        console.log('Ask button element:', askBtn);
        if (askBtn) {
            askBtn.onclick = () => this.askQuestion();
        }

        const hintBtn = document.getElementById('hint-button');
        console.log('Hint button element:', hintBtn);
        if (hintBtn) {
            hintBtn.onclick = () => {
                console.log('Hint button clicked!');
                this.getHint();
            };
            // Also add addEventListener as backup
            hintBtn.addEventListener('click', () => {
                console.log('Hint button clicked via addEventListener!');
            });
        } else {
            console.error('Hint button not found!');
        }

        const revealBtn = document.getElementById('reveal-button');
        console.log('Reveal button element:', revealBtn);
        if (revealBtn) {
            revealBtn.onclick = () => {
                console.log('Reveal button clicked!');
                this.revealAnswer();
            };
            // Also add addEventListener as backup
            revealBtn.addEventListener('click', () => {
                console.log('Reveal button clicked via addEventListener!');
            });
        } else {
            console.error('Reveal button not found!');
        }

        const solveBtn = document.getElementById('solve-button');
        if (solveBtn) {
            solveBtn.onclick = () => this.showSolutionModal();
        }

        const submitSolutionBtn = document.getElementById('submit-solution');
        if (submitSolutionBtn) {
            submitSolutionBtn.onclick = () => this.submitSolution();
        }

        const cancelSolutionBtn = document.getElementById('cancel-solution');
        if (cancelSolutionBtn) {
            cancelSolutionBtn.onclick = () => this.hideSolutionModal();
        }

        const playAgainBtn = document.getElementById('play-again');
        if (playAgainBtn) {
            playAgainBtn.onclick = () => location.reload();
        }

        const backToHomeBtn = document.getElementById('back-to-home');
        if (backToHomeBtn) {
            backToHomeBtn.onclick = () => this.backToHome();
        }

        const homeLink = document.getElementById('home-link');
        if (homeLink) {
            homeLink.onclick = (e) => {
                e.preventDefault();
                this.backToHome();
            };
        }

        // Enter key to submit question
        const questionInput = document.getElementById('question-input');
        if (questionInput) {
            questionInput.onkeypress = (e) => {
                if (e.key === 'Enter') this.askQuestion();
            };
        }

        // Tab switching
        document.querySelectorAll('.tab-btn').forEach(btn => {
            btn.onclick = () => this.switchTab(btn.dataset.tab);
        });

        // Mode switching (Text/Voice)
        document.querySelectorAll('.mode-btn').forEach(btn => {
            btn.onclick = () => this.switchMode(btn.dataset.mode);
        });

        // Difficulty filter buttons
        document.querySelectorAll('.filter-btn').forEach(btn => {
            btn.onclick = () => {
                const lang = btn.dataset.lang;
                const difficulty = btn.dataset.difficulty;

                // Update active state for this language's filters
                document.querySelectorAll(`.filter-btn[data-lang="${lang}"]`).forEach(b =>
                    b.classList.remove('active')
                );
                btn.classList.add('active');

                // Filter scenarios
                this.filterScenarios(difficulty, lang);
            };
        });

        // Random scenario buttons
        const randomBtnEn = document.getElementById('random-btn-en');
        if (randomBtnEn) {
            randomBtnEn.onclick = () => this.getRandomScenario('en');
        }

        const randomBtnZh = document.getElementById('random-btn-zh');
        if (randomBtnZh) {
            randomBtnZh.onclick = () => this.getRandomScenario('zh');
        }

        // Generate AI scenario buttons
        const generateBtnEn = document.getElementById('generate-btn-en');
        if (generateBtnEn) {
            generateBtnEn.onclick = () => this.generateAIScenario('en');
        }

        const generateBtnZh = document.getElementById('generate-btn-zh');
        if (generateBtnZh) {
            generateBtnZh.onclick = () => this.generateAIScenario('zh');
        }

        // TTS toggle button
        const ttsToggle = document.getElementById('tts-toggle');
        if (ttsToggle) {
            ttsToggle.onclick = () => this.toggleTTS();
        }

        // Voice mode controls
        const voiceTalkBtn = document.getElementById('voice-talk-button');
        if (voiceTalkBtn) {
            voiceTalkBtn.onmousedown = () => this.startVoiceTalking();
            voiceTalkBtn.onmouseup = () => this.stopVoiceTalking();
            voiceTalkBtn.ontouchstart = (e) => { e.preventDefault(); this.startVoiceTalking(); };
            voiceTalkBtn.ontouchend = (e) => { e.preventDefault(); this.stopVoiceTalking(); };
        }
    }

    async toggleTTS() {
        const ttsButton = document.getElementById('tts-toggle');
        const ttsIcon = document.getElementById('tts-icon');

        if (!ttsButton || !ttsIcon) {
            console.error('TTS button or icon not found');
            return;
        }

        if (this.isPlaying) {
            // Stop audio
            this.stopTTS();
        } else {
            // Start audio
            if (!this.currentStoryText) {
                alert('No story text available to read.');
                return;
            }

            try {
                // Disable button and show loading state
                ttsButton.disabled = true;
                ttsIcon.textContent = '⏳';

                // Fetch audio from backend
                const response = await fetch('/api/tts/generate', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ text: this.currentStoryText })
                });

                if (!response.ok) {
                    throw new Error('Failed to generate speech');
                }

                // Get audio blob
                const audioBlob = await response.blob();
                const audioUrl = URL.createObjectURL(audioBlob);

                // Create and play audio
                this.audioPlayer = new Audio(audioUrl);
                this.audioPlayer.play();

                // Update UI
                this.isPlaying = true;
                ttsButton.classList.add('playing');
                ttsIcon.textContent = '⏸️';
                ttsButton.disabled = false;

                // Handle audio end
                this.audioPlayer.onended = () => {
                    this.stopTTS();
                    URL.revokeObjectURL(audioUrl);
                };

                // Handle errors
                this.audioPlayer.onerror = () => {
                    this.stopTTS();
                    URL.revokeObjectURL(audioUrl);
                    alert('Error playing audio.');
                };

            } catch (error) {
                console.error('TTS Error:', error);
                alert('Failed to generate speech. Please try again.');
                ttsButton.disabled = false;
                ttsIcon.textContent = '🔊';
            }
        }
    }

    stopTTS() {
        if (this.audioPlayer) {
            this.audioPlayer.pause();
            this.audioPlayer.currentTime = 0;
            this.audioPlayer = null;
        }

        this.isPlaying = false;
        const ttsButton = document.getElementById('tts-toggle');
        const ttsIcon = document.getElementById('tts-icon');
        if (ttsButton) {
            ttsButton.classList.remove('playing');
            ttsButton.disabled = false;
        }
        if (ttsIcon) {
            ttsIcon.textContent = '🔊';
        }
    }

    async initVoiceMode() {
        const sessionId = this.currentSession?.session_id;
        if (!sessionId) {
            alert('No active game session. Please start a game first.');
            return;
        }

        this.voiceMode = new SimpleVoiceMode(sessionId);
        const initialized = await this.voiceMode.initialize();
        if (!initialized) {
            this.voiceMode = null;
        }
    }

    async startVoiceTalking() {
        // Always check if voiceMode is properly initialized with a mediaRecorder
        if (!this.voiceMode || !this.voiceMode.mediaRecorder) {
            await this.initVoiceMode();
            if (!this.voiceMode || !this.voiceMode.mediaRecorder) {
                console.error('Failed to initialize voice mode');
                return;
            }
        }

        this.voiceMode.startRecording();
    }

    stopVoiceTalking() {
        if (this.voiceMode) {
            this.voiceMode.stopRecording();
        }
    }
}

// Initialize game when page loads
window.onload = () => {
    console.log('Window loaded, initializing TurtleSoupGame...');
    const game = new TurtleSoupGame();
    console.log('TurtleSoupGame initialized:', game);
};
