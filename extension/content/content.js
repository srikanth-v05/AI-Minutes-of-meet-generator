/**
 * MeetMind AI - Content Script for Google Meet
 * Provides in-page UI indicator during recording
 */

(function () {
    'use strict';

    let indicatorElement = null;

    // Listen for messages from background/popup
    chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
        if (message.action === 'showRecordingIndicator') {
            showRecordingIndicator();
            sendResponse({ success: true });
        }

        if (message.action === 'hideRecordingIndicator') {
            hideRecordingIndicator();
            sendResponse({ success: true });
        }

        if (message.action === 'checkMeetPage') {
            // Check if we're actually in a meeting
            const inMeeting = document.querySelector('[data-meeting-code]') !== null ||
                (window.location.pathname.length > 1 && window.location.hostname === 'meet.google.com');
            sendResponse({ inMeeting: inMeeting, url: window.location.href });
        }
    });

    function showRecordingIndicator() {
        if (indicatorElement) return;

        indicatorElement = document.createElement('div');
        indicatorElement.id = 'meetmind-recording-indicator';
        indicatorElement.innerHTML = `
      <div class="meetmind-indicator-content">
        <div class="meetmind-pulse"></div>
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
          <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8z" fill="currentColor"/>
          <circle cx="12" cy="12" r="4" fill="#ff6b6b"/>
        </svg>
        <span>MeetMind Recording</span>
      </div>
    `;

        document.body.appendChild(indicatorElement);
    }

    function hideRecordingIndicator() {
        if (indicatorElement) {
            indicatorElement.classList.add('meetmind-fade-out');
            setTimeout(() => {
                indicatorElement?.remove();
                indicatorElement = null;
            }, 300);
        }
    }

    // Auto-detect meeting page
    console.log('MeetMind AI: Content script loaded on Google Meet');
})();
