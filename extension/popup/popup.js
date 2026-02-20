/**
 * MeetMind AI - Chrome Extension Popup Controller
 * Handles recording controls, backend communication, and results display
 */

class MeetMindPopup {
    constructor() {
        this.isRecording = false;
        this.timerInterval = null;
        this.recordingSeconds = 0;
        this.settings = {
            backendUrl: 'http://localhost:8000',
            audioQuality: 'medium',
            autoProcess: true
        };

        this.init();
    }

    async init() {
        await this.loadSettings();
        this.bindElements();
        this.bindEvents();
        this.checkBackendConnection();
        this.checkRecordingState();
    }

    bindElements() {
        // Status
        this.statusBadge = document.getElementById('statusBadge');
        this.connectionBar = document.getElementById('connectionBar');

        // Recording
        this.recordingSection = document.getElementById('recordingSection');
        this.btnStartRecording = document.getElementById('btnStartRecording');
        this.btnStopRecording = document.getElementById('btnStopRecording');
        this.timerDisplay = document.getElementById('timerDisplay');
        this.timerValue = document.getElementById('timerValue');
        this.timerProgress = document.getElementById('timerProgress');
        this.waveform = document.getElementById('waveform');
        this.waveformCanvas = document.getElementById('waveformCanvas');
        this.meetingInfo = document.getElementById('meetingInfo');
        this.meetingName = document.getElementById('meetingName');

        // Processing
        this.processingSection = document.getElementById('processingSection');
        this.stepTranscribe = document.getElementById('stepTranscribe');
        this.stepDiarize = document.getElementById('stepDiarize');
        this.stepAnalyze = document.getElementById('stepAnalyze');

        // Results
        this.resultsSection = document.getElementById('resultsSection');
        this.meetingTitle = document.getElementById('meetingTitle');
        this.sentimentBadge = document.getElementById('sentimentBadge');
        this.sentimentText = document.getElementById('sentimentText');
        this.participantsList = document.getElementById('participantsList');
        this.executiveSummary = document.getElementById('executiveSummary');
        this.discussionPoints = document.getElementById('discussionPoints');
        this.transcriptContent = document.getElementById('transcriptContent');
        this.decisionsList = document.getElementById('decisionsList');
        this.actionItems = document.getElementById('actionItems');
        this.deadlinesList = document.getElementById('deadlinesList');
        this.jsonOutput = document.getElementById('jsonOutput');

        // Error
        this.errorSection = document.getElementById('errorSection');
        this.errorMessage = document.getElementById('errorMessage');

        // Settings
        this.settingsModal = document.getElementById('settingsModal');
    }

    bindEvents() {
        // Recording buttons
        this.btnStartRecording.addEventListener('click', () => this.startRecording());
        this.btnStopRecording.addEventListener('click', () => this.stopRecording());

        // Tab navigation
        document.querySelectorAll('.tab-btn').forEach(btn => {
            btn.addEventListener('click', (e) => this.switchTab(e.currentTarget.dataset.tab));
        });

        // Settings
        document.getElementById('settingsLink').addEventListener('click', (e) => {
            e.preventDefault();
            this.settingsModal.style.display = 'flex';
        });
        document.getElementById('closeSettings').addEventListener('click', () => {
            this.settingsModal.style.display = 'none';
        });
        document.getElementById('saveSettings').addEventListener('click', () => this.saveSettings());

        // Results actions
        document.getElementById('btnCopyJson').addEventListener('click', () => this.copyJson());
        document.getElementById('btnDownload').addEventListener('click', () => this.downloadResults());
        document.getElementById('btnNewRecording').addEventListener('click', () => this.resetToRecording());

        // Error retry
        document.getElementById('btnRetry').addEventListener('click', () => this.resetToRecording());
    }

    // ── Settings ────────────────────────────────────────────────

    async loadSettings() {
        try {
            const stored = await chrome.storage.local.get('meetmind_settings');
            if (stored.meetmind_settings) {
                this.settings = { ...this.settings, ...stored.meetmind_settings };
            }
        } catch (e) {
            console.log('Using default settings');
        }
        // Apply to UI
        const urlInput = document.getElementById('backendUrl');
        const qualitySelect = document.getElementById('audioQuality');
        const autoProcess = document.getElementById('autoProcess');
        if (urlInput) urlInput.value = this.settings.backendUrl;
        if (qualitySelect) qualitySelect.value = this.settings.audioQuality;
        if (autoProcess) autoProcess.checked = this.settings.autoProcess;
    }

    async saveSettings() {
        this.settings.backendUrl = document.getElementById('backendUrl').value.replace(/\/$/, '');
        this.settings.audioQuality = document.getElementById('audioQuality').value;
        this.settings.autoProcess = document.getElementById('autoProcess').checked;

        try {
            await chrome.storage.local.set({ meetmind_settings: this.settings });
        } catch (e) {
            console.error('Failed to save settings:', e);
        }

        this.settingsModal.style.display = 'none';
        this.checkBackendConnection();
    }

    // ── Backend Connection ──────────────────────────────────────

    async checkBackendConnection() {
        try {
            const res = await fetch(`${this.settings.backendUrl}/health`, {
                method: 'GET',
                signal: AbortSignal.timeout(5000)
            });
            if (res.ok) {
                this.connectionBar.classList.remove('disconnected');
                this.connectionBar.innerHTML = '<span class="material-icons-round">cloud_done</span><span>Backend Connected</span>';
            } else {
                throw new Error('Backend not healthy');
            }
        } catch (e) {
            this.connectionBar.classList.add('disconnected');
            this.connectionBar.innerHTML = '<span class="material-icons-round">cloud_off</span><span>Backend Disconnected</span>';
        }
    }

    // ── Recording State ─────────────────────────────────────────

    async checkRecordingState() {
        try {
            const state = await chrome.storage.local.get('meetmind_recording_state');
            if (state.meetmind_recording_state?.isRecording) {
                this.isRecording = true;
                this.recordingSeconds = state.meetmind_recording_state.seconds || 0;
                this.showRecordingUI();
                this.startTimer();
            }
        } catch (e) {
            console.log('No active recording state');
        }
    }

    // ── Recording Controls ──────────────────────────────────────

    async startRecording() {
        try {
            // Send message to background service worker
            const response = await chrome.runtime.sendMessage({ action: 'startRecording' });

            if (response?.success) {
                this.isRecording = true;
                this.recordingSeconds = 0;
                this.showRecordingUI();
                this.startTimer();
                this.startWaveformAnimation();

                await chrome.storage.local.set({
                    meetmind_recording_state: { isRecording: true, seconds: 0, startTime: Date.now() }
                });
            } else {
                this.showError(response?.error || 'Failed to start recording. Make sure you are on a Google Meet tab.');
            }
        } catch (e) {
            this.showError('Failed to start recording: ' + e.message);
        }
    }

    async stopRecording() {
        try {
            const response = await chrome.runtime.sendMessage({ action: 'stopRecording' });

            this.isRecording = false;
            this.stopTimer();
            this.stopWaveformAnimation();

            await chrome.storage.local.set({
                meetmind_recording_state: { isRecording: false, seconds: 0 }
            });

            if (response?.success && response.audioData) {
                // Convert base64 data URL back to blob for upload
                const res = await fetch(response.audioData);
                const blob = await res.blob();
                if (this.settings.autoProcess) {
                    this.processMeeting(blob, response.mimeType || 'audio/webm');
                }
            } else {
                this.showError(response?.error || 'Failed to stop recording');
            }
        } catch (e) {
            this.showError('Failed to stop recording: ' + e.message);
        }
    }

    showRecordingUI() {
        this.btnStartRecording.style.display = 'none';
        this.btnStopRecording.style.display = 'flex';
        this.timerDisplay.style.display = 'block';
        this.waveform.style.display = 'block';
        this.statusBadge.classList.add('recording');
        this.statusBadge.querySelector('.status-text').textContent = 'Recording';
    }

    // ── Timer ────────────────────────────────────────────────────

    startTimer() {
        this.timerInterval = setInterval(() => {
            this.recordingSeconds++;
            const mins = Math.floor(this.recordingSeconds / 60).toString().padStart(2, '0');
            const secs = (this.recordingSeconds % 60).toString().padStart(2, '0');
            this.timerValue.textContent = `${mins}:${secs}`;

            // Update progress ring (full circle = 60 min)
            const maxSeconds = 3600;
            const progress = Math.min(this.recordingSeconds / maxSeconds, 1);
            const offset = 283 - (283 * progress);
            this.timerProgress.style.strokeDashoffset = offset;

            // Save state
            chrome.storage.local.set({
                meetmind_recording_state: { isRecording: true, seconds: this.recordingSeconds }
            }).catch(() => { });
        }, 1000);
    }

    stopTimer() {
        if (this.timerInterval) {
            clearInterval(this.timerInterval);
            this.timerInterval = null;
        }
    }

    // ── Waveform Animation ──────────────────────────────────────

    startWaveformAnimation() {
        const canvas = this.waveformCanvas;
        const ctx = canvas.getContext('2d');
        const width = canvas.width;
        const height = canvas.height;

        this.waveformAnimFrame = null;
        const animate = () => {
            ctx.clearRect(0, 0, width, height);
            const bars = 40;
            const barWidth = width / bars - 2;
            const gradient = ctx.createLinearGradient(0, 0, width, 0);
            gradient.addColorStop(0, '#6c5ce7');
            gradient.addColorStop(1, '#a29bfe');

            for (let i = 0; i < bars; i++) {
                const barHeight = Math.random() * (height * 0.8) + height * 0.1;
                const x = i * (barWidth + 2);
                const y = (height - barHeight) / 2;
                ctx.fillStyle = gradient;
                ctx.fillRect(x, y, barWidth, barHeight);
            }

            if (this.isRecording) {
                this.waveformAnimFrame = requestAnimationFrame(animate);
            }
        };
        animate();
    }

    stopWaveformAnimation() {
        if (this.waveformAnimFrame) {
            cancelAnimationFrame(this.waveformAnimFrame);
        }
    }

    // ── Process Meeting ─────────────────────────────────────────

    async processMeeting(audioBlob, mimeType = 'audio/webm') {
        this.showProcessing();

        try {
            // Step 1: Transcribing
            this.activateStep('stepTranscribe');

            // Use correct file extension based on actual audio format
            const ext = mimeType.includes('webm') ? '.webm' :
                mimeType.includes('ogg') ? '.ogg' :
                    mimeType.includes('mp3') ? '.mp3' : '.webm';
            const filename = `meeting_audio${ext}`;

            const formData = new FormData();
            formData.append('audio', audioBlob, filename);

            const response = await fetch(`${this.settings.backendUrl}/process-meeting`, {
                method: 'POST',
                body: formData
            });

            // Check for errors immediately
            if (!response.ok) {
                const err = await response.json().catch(() => ({}));
                throw new Error(err.detail || `Server error: ${response.status}`);
            }

            this.completeStep('stepTranscribe');

            // Step 2: Diarization (simulated progress)
            this.activateStep('stepDiarize');
            await this.delay(500);
            this.completeStep('stepDiarize');

            // Step 3: AI Analysis
            this.activateStep('stepAnalyze');
            await this.delay(500);

            const result = await response.json();
            this.completeStep('stepAnalyze');

            await this.delay(300);
            this.showResults(result);

        } catch (e) {
            this.showError('Processing failed: ' + e.message);
        }
    }

    // ── Processing UI ───────────────────────────────────────────

    showProcessing() {
        this.recordingSection.style.display = 'none';
        this.resultsSection.style.display = 'none';
        this.errorSection.style.display = 'none';
        this.processingSection.style.display = 'flex';
        this.statusBadge.classList.remove('recording');
        this.statusBadge.classList.add('processing');
        this.statusBadge.querySelector('.status-text').textContent = 'Processing';

        // Reset steps
        ['stepTranscribe', 'stepDiarize', 'stepAnalyze'].forEach(id => {
            document.getElementById(id).classList.remove('active', 'completed');
        });
    }

    activateStep(stepId) {
        document.getElementById(stepId).classList.add('active');
    }

    completeStep(stepId) {
        const el = document.getElementById(stepId);
        el.classList.remove('active');
        el.classList.add('completed');
    }

    // ── Results Display ─────────────────────────────────────────

    showResults(data) {
        this.processingSection.style.display = 'none';
        this.recordingSection.style.display = 'none';
        this.errorSection.style.display = 'none';
        this.resultsSection.style.display = 'block';
        this.statusBadge.classList.remove('recording', 'processing');
        this.statusBadge.querySelector('.status-text').textContent = 'Complete';

        const minutes = data.minutes || data;

        // Title
        this.meetingTitle.textContent = minutes.meeting_title || 'Meeting Results';

        // Sentiment
        const sentiment = (minutes.sentiment || 'neutral').toLowerCase();
        this.sentimentBadge.className = `sentiment-badge ${sentiment}`;
        this.sentimentText.textContent = minutes.sentiment || 'Neutral';
        const sentimentIcons = { positive: 'mood', neutral: 'sentiment_neutral', tense: 'mood_bad', mixed: 'swap_horiz' };
        this.sentimentBadge.querySelector('.material-icons-round').textContent = sentimentIcons[sentiment] || 'mood';

        // Participants
        this.participantsList.innerHTML = '';
        (minutes.participants || []).forEach((p, i) => {
            const chip = document.createElement('div');
            chip.className = 'participant-chip';
            chip.innerHTML = `<div class="avatar avatar-${i % 6}">${p.charAt(0).toUpperCase()}</div><span>${p}</span>`;
            this.participantsList.appendChild(chip);
        });

        // Summary
        this.executiveSummary.textContent = minutes.executive_summary || data.summary || 'No summary available';

        // Discussion Points
        this.discussionPoints.innerHTML = '';
        (minutes.discussion_points || []).forEach(point => {
            const li = document.createElement('li');
            li.textContent = point;
            this.discussionPoints.appendChild(li);
        });

        // Transcript
        this.transcriptContent.innerHTML = '';
        const transcript = data.transcript || '';
        const lines = transcript.split('\n').filter(l => l.trim());
        lines.forEach(line => {
            const div = document.createElement('div');
            div.className = 'transcript-line';
            const match = line.match(/\[(\d{2}:\d{2}(?::\d{2})?)\]\s*(Speaker_?\d+|[^:]+):\s*(.*)/i);
            if (match) {
                div.innerHTML = `<span class="timestamp">[${match[1]}]</span><span class="speaker">${match[2]}:</span><span class="text">${match[3]}</span>`;
            } else {
                const speakerMatch = line.match(/(Speaker_?\d+|[^:]+):\s*(.*)/i);
                if (speakerMatch) {
                    div.innerHTML = `<span class="speaker">${speakerMatch[1]}:</span><span class="text">${speakerMatch[2]}</span>`;
                } else {
                    div.innerHTML = `<span class="text">${line}</span>`;
                }
            }
            this.transcriptContent.appendChild(div);
        });

        // Decisions
        this.decisionsList.innerHTML = '';
        (minutes.decisions || []).forEach(d => {
            const li = document.createElement('li');
            li.textContent = d;
            this.decisionsList.appendChild(li);
        });

        // Action Items
        this.actionItems.innerHTML = '';
        (minutes.action_items || []).forEach(item => {
            const div = document.createElement('div');
            div.className = 'action-item';
            let deadlineHtml = '';
            if (item.deadline) {
                deadlineHtml = `<div class="action-deadline"><span class="material-icons-round">schedule</span>${item.deadline}</div>`;
            }
            div.innerHTML = `
        <div class="action-icon"><span class="material-icons-round">task_alt</span></div>
        <div class="action-details">
          <div class="action-person">${item.person || 'Unassigned'}</div>
          <div class="action-task">${item.task}</div>
          ${deadlineHtml}
        </div>`;
            this.actionItems.appendChild(div);
        });

        // Deadlines
        this.deadlinesList.innerHTML = '';
        (minutes.deadlines || []).forEach(d => {
            const li = document.createElement('li');
            li.textContent = d;
            this.deadlinesList.appendChild(li);
        });

        // JSON output
        this.jsonOutput.textContent = JSON.stringify(data, null, 2);

        // Store results
        this.currentResults = data;
    }

    // ── Error Display ───────────────────────────────────────────

    showError(message) {
        this.recordingSection.style.display = 'none';
        this.processingSection.style.display = 'none';
        this.resultsSection.style.display = 'none';
        this.errorSection.style.display = 'flex';
        this.errorMessage.textContent = message;
        this.statusBadge.classList.remove('recording', 'processing');
        this.statusBadge.querySelector('.status-text').textContent = 'Error';
    }

    resetToRecording() {
        this.recordingSection.style.display = 'flex';
        this.processingSection.style.display = 'none';
        this.resultsSection.style.display = 'none';
        this.errorSection.style.display = 'none';
        this.btnStartRecording.style.display = 'flex';
        this.btnStopRecording.style.display = 'none';
        this.timerDisplay.style.display = 'none';
        this.waveform.style.display = 'none';
        this.timerValue.textContent = '00:00';
        this.timerProgress.style.strokeDashoffset = 283;
        this.recordingSeconds = 0;
        this.statusBadge.classList.remove('recording', 'processing');
        this.statusBadge.querySelector('.status-text').textContent = 'Ready';
    }

    // ── Tab Switching ───────────────────────────────────────────

    switchTab(tabId) {
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));
        document.querySelector(`[data-tab="${tabId}"]`).classList.add('active');
        document.getElementById(`tab${tabId.charAt(0).toUpperCase() + tabId.slice(1)}`).classList.add('active');
    }

    // ── Utility Actions ─────────────────────────────────────────

    copyJson() {
        if (this.currentResults) {
            navigator.clipboard.writeText(JSON.stringify(this.currentResults, null, 2));
            const btn = document.getElementById('btnCopyJson');
            const originalText = btn.innerHTML;
            btn.innerHTML = '<span class="material-icons-round">check</span>Copied!';
            setTimeout(() => { btn.innerHTML = originalText; }, 2000);
        }
    }

    downloadResults() {
        if (this.currentResults) {
            const blob = new Blob([JSON.stringify(this.currentResults, null, 2)], { type: 'application/json' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `meetmind_${new Date().toISOString().slice(0, 10)}.json`;
            a.click();
            URL.revokeObjectURL(url);
        }
    }

    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }
}

// Initialize popup
document.addEventListener('DOMContentLoaded', () => {
    new MeetMindPopup();
});
