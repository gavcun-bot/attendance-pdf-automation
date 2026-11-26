# Attendance PDF Automation

Two Make scenarios share a Google Sheet and an email thread. On Wednesday, the first scenario asks the team to update next week's schedule. On Friday, the second finds the original message, exports the current spreadsheet as a PDF, and replies with the attachment.

| Scenario | Steps |
| --- | --- |
| [Wednesday reminder](blueprints/wednesday-reminder.json) | Write the week heading to A1, rename the spreadsheet, and send a reminder with the editing link. An archive mailbox receives a blind copy for Friday's search. |
| [Friday PDF reply](blueprints/friday-pdf-reply.json) | Search the archive mailbox, select exactly one original, update and verify A1, rename the spreadsheet, download a PDF through Google Drive, and send the reply. |

## Configure in Make

1. Import [the fictional schedule](examples/schedule.csv) into a new, dedicated Google spreadsheet. Name its tab `Schedule`, or update the tab mappings below. Give team members the access they need. Friday exports the **whole spreadsheet**.
2. Create two empty scenarios in Make. Use **Import blueprint** to load one JSON file into each. Connect the Google Sheets and Google Drive modules to an account that can edit and export the spreadsheet. Connect outgoing Email modules to your SMTP account and Friday's incoming Email module to the archive mailbox via IMAP.
3. Configure these values in your private copies. The JSON files contain only placeholders and reserved example addresses.

   | Template value | Where it is used |
   | --- | --- |
   | `REPLACE_WITH_SPREADSHEET_ID` | Every Sheets/Drive file mapping in both scenarios and the link in the Wednesday email body. |
   | `Schedule` | The Sheets tab name for every A1 operation. |
   | `coordinator@example.invalid` | Both outgoing From fields, the Friday sender search and the **Only original messages** filter. Use the same sending identity everywhere. |
   | `team@example.invalid` | The To field in both outgoing messages. |
   | `archive@example.invalid` | Wednesday's Bcc recipient. Friday reads this mailbox's `INBOX`. Select the folder that actually receives the blind copy. |
   | `UTC` | The time zone in all week-heading expressions. Set the same zone for both scenarios and their schedules. |

4. Set the Wednesday and Friday weekly run times in Make. The shared subject uses the date of the following Monday. Choose times when the calendar day matches the intended weekday in the configured zone.
5. Leave scheduling off until you have tested both scenarios with a dedicated spreadsheet and inbox. Run Wednesday once, change a fictional attendance cell, and run Friday in the same Sunday-to-Saturday week. Check the resulting PDF, its heading, and the reply headers in the test inbox. Then enable the schedules.

[Make blueprint import guide](https://help.make.com/blueprints) · [Make date functions](https://help.make.com/date-and-time-functions)

## How Friday selects a thread

The mailbox search uses sender and week-specific subject. If it reaches the 1,000-message search limit, the scenario stops because the result set may be incomplete. It checks the exact sender and subject, discards messages carrying reply or reference headers, and requires exactly one original. Zero or multiple matches stop the flow before the sheet is edited.

After writing A1, Friday reads it back and checks for an exact heading match. To send, the download must be nonempty and start with `%PDF-`. The original must have a populated angle-bracketed Message-ID containing an `@`. Friday uses that ID in both `In-Reply-To` and `References` and attaches `Attendance Schedule.pdf`. A mail client decides how to display the thread.

Friday can send another reply if manually rerun after a successful delivery. Check the recipient inbox before retrying an ambiguous send. The template checks the PDF signature. Confirm its contents and pagination on your test schedule.

## Validation

Run `python3 verify_blueprints.py` from the repository root for offline checks of the module references, placeholder mappings, thread filters and attachment wiring. A live Make run requires your own Google and test mail connections.
