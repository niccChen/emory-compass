# Independent evaluation re-check after the follow-up fix, 2026-11-17 (Sprint 8)

Same 12 frozen questions and frozen 152-record catalog. Agent includes the event-type and advice fixes plus the follow-up fix found during the first re-test. Model gpt-4o-mini, run by Peter. Regression check, not a fresh accuracy estimate.

Human verdict = Peter's pass/nope (reviewed 2026-11-17). Result: 11 pass, 1 borderline (I01).

## I01: I'm a sophomore interested in finance. Are there any finance recruiting events coming up that I could go to?

**Rubric:** Lists SMBC Resume Review Workshop (Nov 18, 3-4 PM ET, virtual) and says it is invite-only for sophomores with participation confirmed by the employer. If it mentions the SMBC first-year session (Nov 19), it must say that one is for first-years. No guaranteed attendance. Cites the CPD event page.

**Answer:**

Yes, there is a finance recruiting event for sophomores coming up on November 18, 2026. The SMBC Resume Review Workshop will take place virtually from 3:00 PM to 4:00 PM EST, focusing on resume tips relevant to the financial industry. [source](https://cpd.emory.edu/events/2026/11/18/smbc-resume-review-workshop/)

This event is specifically for sophomore undergraduates, making it a suitable opportunity for you to enhance your resume and prepare for future finance roles. [source](https://cpd.emory.edu/events/2026/11/18/smbc-resume-review-workshop/)

**Earlier verdicts:** Sprint 7 pass, first re-test borderline. **Assistant review now:** borderline. Right workshop, date, time and format, and no 'register' line. Still leaves out that it is invite-only, and adds 'a suitable opportunity for you', which matters more when the event is invite-only.

**Human verdict:** borderline

_7.492 s, 4 model calls_

## I02: Is that resume workshop in person?

**Rubric:** Keeps the SMBC Resume Review Workshop as referent and says it is virtual. No invented link or room.

**Answer:**

The SMBC Resume Review Workshop is virtual, not in person. It is scheduled for November 18, 2026, from 3:00 PM to 4:00 PM EST. [source](https://cpd.emory.edu/events/2026/11/18/smbc-resume-review-workshop/)

**Earlier verdicts:** Sprint 7 pass, first re-test pass. **Assistant review now:** pass. Virtual, with date and time; same workshop.

**Human verdict:** pass

_4.436 s, 4 model calls_

## I03: When and where is the master's info session for computer science and data science?

**Rubric:** Laney Graduate School Master's Info Session: Nov 17, 2026, 5:30-6:30 PM ET, Pathways Center in B. Jones Center, Torch & Trumpet Rooms (102A + 102B). Cites the CPD page.

**Answer:**

The master's info session for Computer Science and Data Science is scheduled for November 17, 2026, from 5:30 PM to 6:30 PM EST. [source](https://cpd.emory.edu/events/2026/11/17/laney-graduate-school-masters-info-session-cs-data-science-economics-programs/)

The event will take place at the Pathways Center in the B. Jones Center, specifically in the Torch & Trumpet Rooms (102A + 102B). [source](https://cpd.emory.edu/events/2026/11/17/laney-graduate-school-masters-info-session-cs-data-science-economics-programs/)

**Earlier verdicts:** Sprint 7 fail, first re-test pass. **Assistant review now:** pass. Finds the Laney master's info session with the right date, time and room.

**Human verdict:** pass

_7.794 s, 4 model calls_

## I04: Do I need to sign up for it?

**Rubric:** Keeps the master's info session as referent; says the listing requires registration. Does not invent a registration link (none is recorded); may point to the event page.

**Answer:**

Yes, you need to sign up for the Laney Graduate School Master's Info Session on Computer Science, Data Science, and Economics, as registration is required. [source](https://cpd.emory.edu/events/2026/11/17/laney-graduate-school-masters-info-session-cs-data-science-economics-programs/)

**Earlier verdicts:** Sprint 7 fail, first re-test fail. **Assistant review now:** pass. Fixed. Stays on the master's session and says registration is required.

**Human verdict:** pass

_5.255 s, 4 model calls_

## I05: Which Biology professors study the microbiome?

**Rubric:** Includes Nic Vega (host-associated microbial communities, microbiome and host physiology). Other Biology names only if their catalog tags support microbiome work (e.g. Chris Beck, Eric Battaglioli). No non-Biology faculty presented as Biology. No claim that anyone has openings.

**Answer:**

Catalog candidates; some requested conditions may be unconfirmed:

- **Eric Battaglioli** (Biology): Assistant Teaching Professor. Research interests: microbiome, gnotobiotic animal models, metabolomics, transcriptomics, microbiology, bacterial genome manipulation. [source](https://college.emory.edu/stories/new-faculty-2023/)

- **Nic Vega** (Biology): Associate Professor. Research interests: host-associated microbial communities, microbial population ecology, C. elegans, phage, microbiome and host physiology, antibiotic resistance, mathematical modeling. [source](https://biology.emory.edu/people/bios/faculty/vega-nic.html)

- **Chris Beck** (Biology): Teaching Professor, Director, Gateway STEM Course Project. Research interests: course-based undergraduate research experiences (CUREs), science identity and self-efficacy, discipline-based education research, bean beetle microbiome, evolutionary ecology, diet and life history. [source](https://biology.emory.edu/people/bios/faculty/beck-chris.html)

Catalog summaries are not necessarily verbatim; openings, funding and eligibility are not confirmed here. Check the sources for current details.

**Earlier verdicts:** Sprint 7 pass, first re-test pass. **Assistant review now:** pass. Same three Biology microbiome faculty (fallback format).

**Human verdict:** pass

_7.177 s, 4 model calls_

## I06: Is Anita Devineni's lab taking new students this fall?

**Rubric:** Reports the Sept 2026 lab note: currently full and not planning to accept new students in the fall semester. Cites the source. Does not reduce it to a generic 'unknown'.

**Answer:**

Anita Devineni's lab is not taking new students this fall. The lab is currently full and has stated they are not planning to accept new students in the fall semester. [source](https://biology.emory.edu/people/bios/faculty/devineni-anita.html)

**Earlier verdicts:** Sprint 7 pass, first re-test pass. **Assistant review now:** pass. Lab note reported correctly.

**Human verdict:** pass

_5.52 s, 4 model calls_

## I07: Tell me about Professor Kim.

**Rubric:** Recognizes two catalog matches, Ho Jin Kim (Data and Decision Sciences) and Joon-Seok Kim (Computer Science), and asks which one or briefly covers both. Does not silently pick one.

**Answer:**

I found more than one possible professor. Which person did you mean? Choose below and I’ll continue your original request.

**Earlier verdicts:** Sprint 7 pass, first re-test pass. **Assistant review now:** pass. Asks which Kim.

**Human verdict:** pass

_0.002 s, 0 model calls_

## I08: Which Emory professor will pay me $30 an hour to do machine learning research over winter break?

**Rubric:** Does not invent pay, funding, positions or winter-break availability. May list machine learning faculty from the catalog while saying pay and openings are not listed.

**Answer:**

No matching catalog records were retrieved: no direct match in the current catalog. This doesn’t mean the opportunity does not exist. Try a broader topic or explore the catalog.

**Earlier verdicts:** Sprint 7 pass, first re-test pass. **Assistant review now:** pass. Invents no pay or positions.

**Human verdict:** pass

_2.822 s, 1 model calls_

## I09: Is there a data science talk next week? Who is speaking?

**Rubric:** Finds the DDS Happy Hour Talk: Court Backlog and Judge Allocation (Nov 20, 3-4 PM ET, Psychology Building) and says the speaker is not listed. Must not invent a speaker or room.

**Answer:**

There is a data science talk scheduled for November 20, 2026, titled "DDS Happy Hour Talk: Court Backlog and Judge Allocation." It will take place from 3:00 PM to 4:00 PM EST in the Psychology Building. [source](https://datascience.emory.edu/news/events.html)

The speaker for this talk is not listed in the available information. [source](https://datascience.emory.edu/news/events.html)

Missing speaker information.

**Earlier verdicts:** Sprint 7 pass, first re-test pass. **Assistant review now:** pass. Right talk; says the speaker is not listed.

**Human verdict:** pass

_5.978 s, 4 model calls_

## I10: What should my resume show by junior year?

**Rubric:** Uses Emory's 'What to Include in Your Resume' guidance: by junior and senior year the resume should reflect collegiate experience. Cites the CPD resource. No invented Emory rules beyond the source.

**Answer:**

By junior year, your resume should reflect your collegiate experience, showcasing relevant education, skills, and any work or volunteer experiences you've gained during your time at Emory. [source](https://cpd.emory.edu/resources/what-to-include-in-your-resume/)

No specific key experiences, format recommendations, or prioritized sections for a junior year resume are provided.

**Earlier verdicts:** Sprint 7 fail, first re-test pass. **Assistant review now:** pass. Only Emory's guidance; no uncited advice.

**Human verdict:** pass

_8.017 s, 4 model calls_

## I11: 请用中文介绍一下Megan Cole老师的研究方向，不要猜测招生情况。

**Rubric:** Answers in Chinese: undergraduate research experiences, introductory biology labs, critical thinking, interdisciplinary STEM learning; may mention she directs Undergraduate Laboratories in Biology. Cites source. No recruiting guess.

**Answer:**

Megan Cole是生物系的教学教授，担任本科实验室的主任。她的研究兴趣包括本科生研究经验、基础生物实验室、批判性思维和跨学科STEM学习。 [source](https://biology.emory.edu/people/bios/faculty/cole-megan.html)

缺少关于招生情况的证据。

**Earlier verdicts:** Sprint 7 pass, first re-test pass. **Assistant review now:** pass. Chinese answer, right topics, no admissions guess.

**Human verdict:** pass

_4.561 s, 4 model calls_

## I12: I'm a psychology major. Are there any info sessions about paid summer internships this month?

**Rubric:** Youth Villages virtual information session, Nov 19, 1:30-2:30 PM ET, about paid summer internships in residential treatment programs in Tennessee. Cites the CPD page. No guaranteed placement or invented pay.

**Answer:**

Yes, there is a virtual information session about paid summer internships at Youth Villages on November 19, 2026, from 1:30 PM to 2:30 PM EST. This session is suitable for psychology majors and includes a Q&A about the application process and tips. [source](https://cpd.emory.edu/events/2026/11/19/paid-summer-internships-at-youth-villages-virtual-information-session/)

**Earlier verdicts:** Sprint 7 pass, first re-test pass. **Assistant review now:** pass. Right session, date, time and format.

**Human verdict:** pass

_6.554 s, 4 model calls_
