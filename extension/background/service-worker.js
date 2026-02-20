/**
 * MeetMind AI - Background Service Worker
 * Handles tab audio capture via offscreen document and MediaRecorder
 */

let recordingTabId = null;
let offscreenCreated = false;

// Listen for messages from popup
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    if (message.action === 'startRecording') {
        handleStartRecording(sendResponse);
        return true; // async response
    }

    if (message.action === 'stopRecording') {
        handleStopRecording(sendResponse);
        return true;
    }
});

async function handleStartRecording(sendResponse) {
    try {
        // Get the active tab (should be Google Meet)
        const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

        if (!tab) {
            sendResponse({ success: false, error: 'No active tab found' });
            return;
        }

        if (!tab.url?.includes('meet.google.com')) {
            sendResponse({ success: false, error: 'Please navigate to a Google Meet tab first' });
            return;
        }

        recordingTabId = tab.id;

        // Capture the tab audio
        const streamId = await chrome.tabCapture.getMediaStreamId({
            targetTabId: tab.id
        });

        // Create offscreen document for recording
        await ensureOffscreenDocument();

        // Send stream ID to offscreen document to start recording
        chrome.runtime.sendMessage({
            action: 'startCapture',
            target: 'offscreen',
            streamId: streamId,
            tabId: tab.id
        });

        // Show recording indicator on the Google Meet page
        chrome.tabs.sendMessage(tab.id, { action: 'showRecordingIndicator' }).catch(() => { });

        sendResponse({ success: true });

    } catch (error) {
        console.error('Start recording error:', error);
        sendResponse({ success: false, error: error.message });
    }
}

async function handleStopRecording(sendResponse) {
    try {
        // Hide recording indicator on the Google Meet page
        if (recordingTabId) {
            chrome.tabs.sendMessage(recordingTabId, { action: 'hideRecordingIndicator' }).catch(() => { });
        }

        // Tell offscreen document to stop recording
        chrome.runtime.sendMessage({
            action: 'stopCapture',
            target: 'offscreen'
        });

        // Wait for the recording data (base64 encoded from offscreen)
        const waitForData = new Promise((resolve) => {
            const listener = (msg) => {
                if (msg.action === 'recordingComplete') {
                    chrome.runtime.onMessage.removeListener(listener);
                    resolve(msg);
                }
            };
            chrome.runtime.onMessage.addListener(listener);

            // Timeout after 30 seconds (base64 encoding of large files may take time)
            setTimeout(() => {
                chrome.runtime.onMessage.removeListener(listener);
                resolve({ action: 'recordingComplete', error: 'Recording timeout - audio may be too large' });
            }, 30000);
        });

        const result = await waitForData;

        if (result.error) {
            sendResponse({ success: false, error: result.error });
        } else {
            sendResponse({ success: true, audioData: result.audioData, mimeType: result.mimeType });
        }

        recordingTabId = null;

    } catch (error) {
        console.error('Stop recording error:', error);
        sendResponse({ success: false, error: error.message });
    }
}

async function ensureOffscreenDocument() {
    // Use the proper API to check if an offscreen document already exists
    // (the boolean flag is unreliable because service workers get suspended/restarted)
    const existingDocuments = await chrome.offscreen.hasDocument();
    if (existingDocuments) {
        offscreenCreated = true;
        return;
    }

    try {
        await chrome.offscreen.createDocument({
            url: chrome.runtime.getURL('offscreen/offscreen.html'),
            reasons: ['USER_MEDIA'],
            justification: 'Recording tab audio for meeting transcription'
        });
        offscreenCreated = true;
    } catch (e) {
        // Handle race condition: document may have been created between check and create
        if (e.message?.includes('single offscreen document') || e.message?.includes('already exists')) {
            offscreenCreated = true;
        } else {
            throw e;
        }
    }
}

// Clean up on extension unload
chrome.runtime.onSuspend.addListener(() => {
    recordingTabId = null;
    offscreenCreated = false;
});
