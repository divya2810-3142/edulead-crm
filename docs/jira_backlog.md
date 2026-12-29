# EduLead - Jira backlog (project key EDU, Scrum)

Epics: **E1** User and Course Management (EDU-1 to 3) | **E2** Enquiry and Follow-up (EDU-4 to 7) | **E3** Admission and Fees (EDU-8 to 11) | **E4** Quality and Documentation (EDU-12)

| ID | User story | Priority | Points | Sprint |
|---|---|---|---|---|
| EDU-1 | As a user, I want to log in with my role so that I can access only my own functions. | High | 5 | 1 |
| EDU-2 | As an admin, I want to manage counsellors so that only valid staff use the system. | High | 3 | 1 |
| EDU-3 | As an admin, I want to manage courses and fees so that admissions use correct fees. | High | 3 | 1 |
| EDU-4 | As a counsellor, I want to record a student enquiry with name, phone and course so that no lead is lost. | High | 5 | 1 |
| EDU-5 | As a counsellor, I want to schedule a follow-up with date and note so that I contact students on time. | High | 5 | 2 |
| EDU-6 | As a counsellor, I want a dashboard of due and overdue follow-ups so that I get reminders. | High | 5 | 2 |
| EDU-7 | As a counsellor, I want to mark a follow-up as done so that finished work leaves my reminder list. | Medium | 2 | 2 |
| EDU-8 | As a counsellor, I want to convert an enquiry into an admission so that the student's fee is fixed. | High | 5 | 2 |
| EDU-9 | As a counsellor, I want to record a fee payment with a receipt number so that payments are tracked. | High | 8 | 3 |
| EDU-10 | As a counsellor, I want to see paid and pending fees per student so that I can chase dues. | Medium | 3 | 3 |
| EDU-11 | As an admin, I want to export the fee report to CSV so that I can share it. | Low | 2 | 3 |
| EDU-12 | As a team, we want tests and documentation so that quality is verified. | High | 5 | 3 |

Total 51 points. Sprint 1 = 16, Sprint 2 = 17, Sprint 3 = 18 (planned velocity about 17).

Sprint goals: S1 working login, courses and enquiry capture | S2 follow-up reminders and admission | S3 fee payments, reports, testing and documentation.

Suggested acceptance criteria (put in each Jira description):
- EDU-4: phone must be exactly 10 digits; name and course required.
- EDU-5: date cannot be in the past; note required; enquiry status becomes Follow-up.
- EDU-8: an enquiry can be admitted only once; total fee = course fee.
- EDU-9: amount must be positive and not exceed the pending balance; receipt number is shown.

Scrum roles (proposal): Samruddhi = Scrum Master (she is the project manager in the SRS), Divya = Product Owner, both = Development Team.
