# Tester feedback on the 21 October 2026 alert (Milestone 3)

**Date of testing: 14 December 2026.** Two people outside the team read alert version 2 on [`docs/working-core.md`](../../docs/working-core.md) and filled in a short Google Form. Both agreed first that their anonymous answers may be published, and gave feedback in a personal capacity. The form collected no names or emails.

- Raw answers: [`form-responses.csv`](form-responses.csv)
- Telegram button taps: [`alert-responses.csv`](alert-responses.csv)
- The alert they saw: [`alert-v2.txt`](alert-v2.txt) (and version 1, the technical one: [`alert-v1.txt`](alert-v1.txt))

## The two testers

| | Tester 1 | Tester 2 |
|---|---|---|
| Field | Water or electricity utility | Oil and gas (operations, HSE or engineering) |
| Role | Power network operations | Materials engineer |
| Experience | More than 10 years | More than 10 years |
| Based in | UAE | UAE |
| Saw the alert on | Web page | Web page |
| Where is the oil? | "14 km of the Umm Al Quwain" ✅ | "14 km from Umm Al Quwain" ✅ |
| Most at risk, and when? | "Umm Al Quwain, about next 3 days" (place ✅, timing only roughly) | "Umm Al Quwain coastal, next 3 days" (place ✅, timing only roughly) |
| How sure is the system? | "LOW" ✅ | "Lower" ✅ |
| Button they would tap | Confirm | Not sure |
| What they would do next | Make desalination plant staff aware of safety | Inform the person concerned |
| Warning needed | 1 to 2 days | 1 to 2 days |
| Acceptable false alarms | About 1 in 5 | About 1 in 5 |
| Clear (1–5) | 5 | 5 |
| Useful (1–5) | 5 | 5 |
| Trust (1–5) | 5 | 4 |
| What was unclear | "It was clear" | "It was clear" |
| What is missing | A person to contact in an emergency | Who the person to contact is |
| How they find out today | News | Alarm from the central control system |
| Who should get alerts first | Plant safety team | The area in-charge or controller |
| Arabic | Doesn't read Arabic | Doesn't read Arabic |
| Anything else | Add safety precautions to the alert | Say what to do after receiving the alert |

Quotes are short and have typos fixed; the exact words are in the CSV. In Telegram, one **Confirm** tap on version 1 was logged on 14 Dec (anonymous `tester-1` in `alert-responses.csv`); the bot numbers people in order of their first tap, so we cannot link that tap to a form answer.

## What we learned

1. **The core message works.** Both found where the oil is (about 14 km off Umm Al Quwain), which area is at risk (the Umm Al Quwain coast) and that the system is not very sure (low confidence). Both rated clarity 5 of 5 and usefulness 5 of 5; trust was 5 and 4.
2. **Both missed the exact timing.** Both answered "next 3 days", which is the forecast window, not the arrival time. The alert says "some oil is already near the shore" for Umm Al Quwain and gives "23 Oct, about 7 pm" only for the unlikely Naqa'a area, so the time sits on the wrong line to stand out.
3. **1 to 2 days of warning is enough, and about 1 false alarm in 5 is acceptable.** Both gave the same answers. This is a target for the detector: at most about 20% false alarms.
4. **Both asked who to contact and what to do next.** Neither number nor role was in the alert. Both named a site role as the first receiver (the plant safety team, the area in-charge or controller).
5. **The buttons were unclear.** Tester 1 chose Confirm although they could not check the sea themselves; Tester 2 was not sure which to choose. "Confirm" was read as "I believe the alert", not "I saw oil".
6. **Today they find out late.** One learns about oil near the coast from the news, the other from alarms in the site's control system, i.e. when it is already there.
7. **The Arabic is still unchecked.** Neither tester reads Arabic.

## What we changed (alert version 3, sent 15 December 2026)

| Feedback | Change in version 3 |
|---|---|
| What should we do? (both) | A "What to do now" section. Always: tell your site safety team and keep watching for updates; check the shoreline near your site for an oily sheen or smell. If any area is LIKELY, also: get ready to protect water intakes, for example with floating booms. |
| Who do we contact? (both) | "Who to contact: your site safety team first. If oil is confirmed, inform the local environment authority." Roles only, no names or phone numbers. |
| Buttons unclear (both) | Three buttons that describe what the person saw: "✅ I can see oil", "❌ No oil seen", "❔ Can't check", each with Arabic. All three are logged. |
| When will we know more? | "Next satellite check:" with the time of the next Sentinel-1 image of the slick, from the Earth Engine catalogue (24 Oct, about 6 pm UAE time). |

Still to do: make the arrival time stand out (finding 2), and get a native Arabic speaker to check the text (finding 7).

**Update, 23 December 2026: alert version 4** answers finding 2. A new line right under the title gives the arrival time first. If oil is already near a zone, it says so and adds the next zone's first arrival, for example "⏰ Oil is already near the Umm Al Quwain coast. Naqa'a desalination area (approx.): first oil could arrive 23 Oct, about 7 pm UAE time." Otherwise it gives the earliest first arrival among all zones. A first wording of this line was sent to the test group on 23 Dec; the final wording was checked with a dry run only. Text: [`alert-v4.txt`](alert-v4.txt). The testers have not re-rated it yet.
