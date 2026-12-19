# Security and privacy

## Supported version

The current 2.x development line is the focus for fixes. Earlier prototype commits are not supported.

## Intended deployment

This is a local single-user application. Run it on 127.0.0.1; do not publish the upload endpoint directly to the internet. It has no authentication, multitenant isolation, distributed throttling or production-grade upload scanning. The host/origin checks are defense in depth, not a complete security boundary.

The application creates isolated temporary directories for each media request and deletes them after processing. Browser results are kept in memory until you navigate away; downloaded notes remain on your device. The application does not upload transcripts to a language-model API. Faster Whisper may contact its model hosting service to fetch or check weights; the optional CLI YouTube feature contacts YouTube. The local browser/server and OS may retain their own logs or caches.

Do not process untrusted media in sensitive or privileged environments. FFmpeg and model dependencies should stay patched. For a public service, add authentication, isolated media workers, strict streaming body limits, sandboxing, quotas, monitoring and a documented retention policy.

## Reporting a vulnerability

Do not post exploit details, tokens or personal information publicly. Use GitHub's **Security → Report a vulnerability** if private vulnerability reporting is enabled, or contact the repository maintainer privately before public disclosure. Include the affected version, minimal reproduction and impact, without including sensitive user files.
