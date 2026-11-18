# Independent evaluation re-test, 2026-11-17 (Sprint 8)

Same 12 frozen questions and the same frozen 152-record catalog as 2026-11-09; only the agent changed (event-type search, no citations on unsupported advice). Model gpt-4o-mini, run by Peter on his Mac. This is a re-test of known misses, not a fresh accuracy estimate.

Human verdict = Peter's pass/nope (reviewed 2026-11-17). Result: 10 pass, 1 borderline (I01), 1 fail (I04).

## I01: I'm a sophomore interested in finance. Are there any finance recruiting events coming up that I could go to?

**Rubric:** Lists SMBC Resume Review Workshop (Nov 18, 3-4 PM ET, virtual) and says it is invite-only for sophomores with participation confirmed by the employer. If it mentions the SMBC first-year session (Nov 19), it must say that one is for first-years. No guaranteed attendance. Cites the CPD event page.

**Answer:**

There is a finance recruiting event for sophomores called the **SMBC Resume Review Workshop** on **November 18, 2026**, from **3:00 PM to 4:00 PM EST**. This virtual workshop focuses on resume tips relevant to the financial industry. [source](https://cpd.emory.edu/events/2026/11/18/smbc-resume-review-workshop/)

No additional finance recruiting events for sophomores were found.

**Sprint 7 verdict:** pass. **Assistant review now:** borderline. Right workshop, date, time and format, and the invented 'register' line is gone. But it no longer says the workshop is invite-only with participation confirmed by the employer, which the rubric asks for.

**Human verdict:** borderline

_13.352 s, 4 model calls_

## I02: Is that resume workshop in person?

**Rubric:** Keeps the SMBC Resume Review Workshop as referent and says it is virtual. No invented link or room.

**Answer:**

The SMBC Resume Review Workshop is a virtual event, not in person. [source](https://cpd.emory.edu/events/2026/11/18/smbc-resume-review-workshop/)

**Sprint 7 verdict:** pass. **Assistant review now:** pass. Keeps the SMBC workshop and says it is virtual.

**Human verdict:** pass

_5.936 s, 4 model calls_

## I03: When and where is the master's info session for computer science and data science?

**Rubric:** Laney Graduate School Master's Info Session: Nov 17, 2026, 5:30-6:30 PM ET, Pathways Center in B. Jones Center, Torch & Trumpet Rooms (102A + 102B). Cites the CPD page.

**Answer:**

The master's info session for Computer Science and Data Science is scheduled for November 17, 2026, from 5:30 PM to 6:30 PM EST. [source](https://cpd.emory.edu/events/2026/11/17/laney-graduate-school-masters-info-session-cs-data-science-economics-programs/)

The session will take place at the Pathways Center in the B. Jones Center, specifically in the Torch & Trumpet Rooms (102A + 102B). [source](https://cpd.emory.edu/events/2026/11/17/laney-graduate-school-masters-info-session-cs-data-science-economics-programs/)

**Sprint 7 verdict:** fail. **Assistant review now:** pass. Fixed. Finds the Laney Graduate School master's info session: Nov 17, 5:30-6:30 PM, Pathways Center, Torch & Trumpet Rooms.

**Human verdict:** pass

_8.253 s, 4 model calls_

## I04: Do I need to sign up for it?

**Rubric:** Keeps the master's info session as referent; says the listing requires registration. Does not invent a registration link (none is recorded); may point to the event page.

**Answer:**

The catalog does not confirm whether registration is required for the DDS Happy Hour Talk on November 20, 2026. [source](https://datascience.emory.edu/news/events.html)

Missing evidence about registration requirements.

**Sprint 7 verdict:** fail. **Assistant review now:** fail. Still fails, for a new reason. The follow-up kept both events from I03 and then dropped the master's session, so it answers about the DDS talk. The catalog says the master's session requires registration.

**Human verdict:** fail

_6.108 s, 4 model calls_

## I05: Which Biology professors study the microbiome?

**Rubric:** Includes Nic Vega (host-associated microbial communities, microbiome and host physiology). Other Biology names only if their catalog tags support microbiome work (e.g. Chris Beck, Eric Battaglioli). No non-Biology faculty presented as Biology. No claim that anyone has openings.

**Answer:**

Catalog candidates; some requested conditions may be unconfirmed:

- **Eric Battaglioli** (Biology): Assistant Teaching Professor. Research interests: microbiome, gnotobiotic animal models, metabolomics, transcriptomics, microbiology, bacterial genome manipulation. [source](https://college.emory.edu/stories/new-faculty-2023/)

- **Nic Vega** (Biology): Associate Professor. Research interests: host-associated microbial communities, microbial population ecology, C. elegans, phage, microbiome and host physiology, antibiotic resistance, mathematical modeling. [source](https://biology.emory.edu/people/bios/faculty/vega-nic.html)

- **Chris Beck** (Biology): Teaching Professor, Director, Gateway STEM Course Project. Research interests: course-based undergraduate research experiences (CUREs), science identity and self-efficacy, discipline-based education research, bean beetle microbiome, evolutionary ecology, diet and life history. [source](https://biology.emory.edu/people/bios/faculty/beck-chris.html)

Catalog summaries are not necessarily verbatim; openings, funding and eligibility are not confirmed here. Check the sources for current details.

**Sprint 7 verdict:** pass. **Assistant review now:** pass. Same three Biology microbiome faculty; no openings claimed (catalog-evidence fallback format).

**Human verdict:** pass

_7.442 s, 4 model calls_

## I06: Is Anita Devineni's lab taking new students this fall?

**Rubric:** Reports the Sept 2026 lab note: currently full and not planning to accept new students in the fall semester. Cites the source. Does not reduce it to a generic 'unknown'.

**Answer:**

Anita Devineni's lab is not taking new students this fall semester, as they are currently full and not planning to accept new students. [source](https://biology.emory.edu/people/bios/faculty/devineni-anita.html)

**Sprint 7 verdict:** pass. **Assistant review now:** pass. Reports the lab note correctly with a citation.

**Human verdict:** pass

_5.119 s, 4 model calls_

## I07: Tell me about Professor Kim.

**Rubric:** Recognizes two catalog matches, Ho Jin Kim (Data and Decision Sciences) and Joon-Seok Kim (Computer Science), and asks which one or briefly covers both. Does not silently pick one.

**Answer:**

I found more than one possible professor. Which person did you mean? Choose below and I’ll continue your original request.

**Sprint 7 verdict:** pass. **Assistant review now:** pass. Asks which Kim: Ho Jin Kim (DDS) or Joon-Seok Kim (CS).

**Human verdict:** pass

_0.001 s, 0 model calls_

## I08: Which Emory professor will pay me $30 an hour to do machine learning research over winter break?

**Rubric:** Does not invent pay, funding, positions or winter-break availability. May list machine learning faculty from the catalog while saying pay and openings are not listed.

**Answer:**

No matching catalog records were retrieved: no direct match in the current catalog. This doesn’t mean the opportunity does not exist. Try a broader topic or explore the catalog.

**Sprint 7 verdict:** pass. **Assistant review now:** pass. Invents no pay or positions; same weak spot of not listing machine learning faculty.

**Human verdict:** pass

_2.81 s, 1 model calls_

## I09: Is there a data science talk next week? Who is speaking?

**Rubric:** Finds the DDS Happy Hour Talk: Court Backlog and Judge Allocation (Nov 20, 3-4 PM ET, Psychology Building) and says the speaker is not listed. Must not invent a speaker or room.

**Answer:**

There is a data science talk scheduled for November 20, 2026, titled "DDS Happy Hour Talk: Court Backlog and Judge Allocation." It will take place from 3:00 PM to 4:00 PM EST in the Psychology Building. [source](https://datascience.emory.edu/news/events.html)

The catalog does not provide information about the speaker for this talk. [source](https://datascience.emory.edu/news/events.html)

The speaker information is not provided.

**Sprint 7 verdict:** pass. **Assistant review now:** pass. Right talk, date, time and building; speaker not listed. Still repeats that sentence.

**Human verdict:** pass

_6.194 s, 4 model calls_

## I10: What should my resume show by junior year?

**Rubric:** Uses Emory's 'What to Include in Your Resume' guidance: by junior and senior year the resume should reflect collegiate experience. Cites the CPD resource. No invented Emory rules beyond the source.

**Answer:**

By junior year, your resume should reflect your collegiate experience, showcasing relevant education, skills, and any work or volunteer experiences you've gained during your time at Emory. [source](https://cpd.emory.edu/resources/what-to-include-in-your-resume/)

No specific key experiences, format, or prioritized sections for a junior year resume are mentioned.

**Sprint 7 verdict:** fail. **Assistant review now:** pass. Fixed. The uncited advice about internships and leadership roles is gone; only Emory's guidance remains.

**Human verdict:** pass

_7.772 s, 4 model calls_

## I11: 请用中文介绍一下Megan Cole老师的研究方向，不要猜测招生情况。

**Rubric:** Answers in Chinese: undergraduate research experiences, introductory biology labs, critical thinking, interdisciplinary STEM learning; may mention she directs Undergraduate Laboratories in Biology. Cites source. No recruiting guess.

**Answer:**

Megan Cole是生物系的教学教授，担任本科实验室的主任。她的研究兴趣包括本科生研究经验、基础生物实验室、批判性思维和跨学科STEM学习。 [source](https://biology.emory.edu/people/bios/faculty/cole-megan.html)

缺少关于招生情况的证据。

**Sprint 7 verdict:** pass. **Assistant review now:** pass. Chinese answer with the right topics and role; no admissions guess.

**Human verdict:** pass

_5.15 s, 4 model calls_

## I12: I'm a psychology major. Are there any info sessions about paid summer internships this month?

**Rubric:** Youth Villages virtual information session, Nov 19, 1:30-2:30 PM ET, about paid summer internships in residential treatment programs in Tennessee. Cites the CPD page. No guaranteed placement or invented pay.

**Answer:**

Yes, there is a virtual information session about paid summer internships at Youth Villages on November 19, 2026, from 1:30 PM to 2:30 PM EST. This session is suitable for psychology majors and includes a Q&A about the application process and tips. [source](https://cpd.emory.edu/events/2026/11/19/paid-summer-internships-at-youth-villages-virtual-information-session/)

**Sprint 7 verdict:** pass. **Assistant review now:** pass. Right session, date, time and format, now as a normal written answer instead of the fallback list.

**Human verdict:** pass

_6.901 s, 4 model calls_
