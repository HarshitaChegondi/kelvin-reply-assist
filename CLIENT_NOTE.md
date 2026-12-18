# A safer first Monday release

Hi Kelvin team,

I built a working reply-review assistant against the inbox and service-ticket export you sent. It processes all 24 messages, identifies an exact service-ticket number, looks up the current field-service record, and produces a customer-ready draft with the source evidence beside it. The included review screen lets the team search, filter, edit, copy, and approve drafts. It does not send email.

For this first release, 11 routine status messages are marked ready to send because every factual claim comes directly from a matching ticket record. The other 13 are routed to a person: refunds, cancellations, complaints, a safety issue, sensitive ID data, vendor mail, sales outreach, a new installation, and ticket numbers that do not match the export. The microwave burning-smell message is placed first as urgent and gives immediate “keep it unplugged” guidance. The Aadhaar number and phone number are masked in the review output.

I would push back on automatically replying to every email on Monday. The supplied export has no refund ledger, order system, cancellation action, installation policy, or reliable ownership data, and it is already a point-in-time snapshot. A confident-sounding answer in those cases would be invented. Sending all messages and attachments to a model would also disclose more customer data than necessary. The safer launch is: auto-draft the narrow, measurable status flow; require one-click approval initially; and only enable auto-send after we have accuracy and complaint-rate evidence.

Next, I would connect the live inbox and field-service API, group messages into threads, and write reviewer actions back to an audit log. For two weeks I would shadow the team: compare drafts with final replies, capture edits and reasons, and track exact-ticket accuracy, unsupported claims, time saved, reopen rate, and escalation misses. We could then auto-send only the categories that meet an agreed threshold, with a kill switch and daily sample review.

At 1,800 emails a week, this deterministic pass can run on a small service for roughly tens of dollars a month. If we add a model for tone or broader classification, cost should be calculated from measured tokens: `weekly messages × tokens per message × provider rate`, plus monitoring and hosting. I would not choose a model or promise a cost before a one-week token sample and privacy review.

One thing I would change with more time: replace the JSON export with live, versioned service data and re-check the record immediately before any reply is sent.

— Forward Deployed Engineering

