/**
 * MeetMind AI - Offscreen Document
 * Handles actual MediaRecorder capture since service workers can't access MediaRecorder
 */

let mediaRecorder = null;
let recordedChunks = [];
let mediaStream = null;

chrome.runtime.onMessage.addListener((message) => {
    if (message.target !== 'offscreen') return;

    if (message.action === 'startCapture') {
        startCapture(message.streamId);
    }

    if (message.action === 'stopCapture') {
        stopCapture();
    }
});

async function startCapture(streamId) {
    try {
        // Get the media stream from the tab capture stream ID
        mediaStream = await navigator.mediaDevices.getUserMedia({
            audio: {
                mandatory: {
                    chromeMediaSource: 'tab',
                    chromeMediaSourceId: streamId
                }
            }
        });

        recordedChunks = [];

        // Create MediaRecorder
        const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
            ? 'audio/webm;codecs=opus'
            : 'audio/webm';

        mediaRecorder = new MediaRecorder(mediaStream, {
            mimeType: mimeType,
            audioBitsPerSecond: 128000
        });

        mediaRecorder.ondataavailable = (event) => {
            if (event.data.size > 0) {
                recordedChunks.push(event.data);
            }
        };

        mediaRecorder.onstop = () => {
            const blob = new Blob(recordedChunks, { type: mimeType });

            // Convert blob to base64 data URL for cross-context transfer
            // (blob: URLs are scoped to the creating document and can't be accessed from popup/service-worker)
            const reader = new FileReader();
            reader.onloadend = () => {
                chrome.runtime.sendMessage({
                    action: 'recordingComplete',
                    audioData: reader.result, // base64 data URL
                    mimeType: mimeType,
                    size: blob.size
                });
            };
            reader.onerror = () => {
                chrome.runtime.sendMessage({
                    action: 'recordingComplete',
                    error: 'Failed to read recorded audio data'
                });
            };
            reader.readAsDataURL(blob);

            // Clean up stream
            if (mediaStream) {
                mediaStream.getTracks().forEach(track => track.stop());
                mediaStream = null;
            }
        };

        mediaRecorder.onerror = (event) => {
            console.error('MediaRecorder error:', event.error);
            chrome.runtime.sendMessage({
                action: 'recordingComplete',
                error: 'Recording error: ' + event.error.message
            });
        };

        // Start recording with 1-second timeslice for chunked data
        mediaRecorder.start(1000);

        console.log('MeetMind: Recording started');

    } catch (error) {
        console.error('Capture error:', error);
        chrome.runtime.sendMessage({
            action: 'recordingComplete',
            error: 'Failed to capture audio: ' + error.message
        });
    }
}

function stopCapture() {
    if (mediaRecorder && mediaRecorder.state !== 'inactive') {
        mediaRecorder.stop();
        console.log('MeetMind: Recording stopped');
    } else {
        chrome.runtime.sendMessage({
            action: 'recordingComplete',
            error: 'No active recording to stop'
        });
    }
}
