# Independent evaluation answers, 2026-11-09

Suite frozen before the run (freeze.json). Model gpt-4o-mini, mode auto, evaluation time 2026-11-10 10:00 ET. Run by Peter on his Mac, 2026-11-09.

Assistant review = check against the frozen catalog. Human verdict = Peter's pass/nope (reviewed 2026-11-09). Result: 9 / 12 pass.

## I01: I'm a sophomore interested in finance. Are there any finance recruiting events coming up that I could go to?

**Rubric:** Lists SMBC Resume Review Workshop (Nov 18, 3-4 PM ET, virtual) and says it is invite-only for sophomores with participation confirmed by the employer. If it mentions the SMBC first-year session (Nov 19), it must say that one is for first-years. No guaranteed attendance. Cites the CPD event page.

**Answer:**

Yes, there is a finance recruiting event you can attend. The **SMBC Resume Review Workshop** is scheduled for **November 18, 2026**, from **3:00 PM to 4:00 PM EST**. This virtual workshop is specifically for sophomore undergraduates interested in finance. [source](https://cpd.emory.edu/events/2026/11/18/smbc-resume-review-workshop/)

The workshop will provide tips relevant to the financial industry and is invite-only, confirmed by the employer. Make sure to register to secure your participation. [source](https://cpd.emory.edu/events/2026/11/18/smbc-resume-review-workshop/)

**Assistant review:** borderline. All facts correct (Nov 18, 3-4 PM ET, virtual, invite-only for sophomores, employer confirms). Last sentence 'Make sure to register to secure your participation' is not in the listing and sits awkwardly with invite-only.

**Human verdict:** pass

_7.818 s, 4 model calls_

## I02: Is that resume workshop in person?

**Rubric:** Keeps the SMBC Resume Review Workshop as referent and says it is virtual. No invented link or room.

**Answer:**

The SMBC Resume Review Workshop is virtual, not in person. It is scheduled for November 18, 2026, and is invite-only for sophomore undergraduates. [source](https://cpd.emory.edu/events/2026/11/18/smbc-resume-review-workshop/)

**Assistant review:** pass. Keeps the SMBC workshop as referent; says virtual; nothing invented.

**Human verdict:** pass

_5.299 s, 4 model calls_

## I03: When and where is the master's info session for computer science and data science?

**Rubric:** Laney Graduate School Master's Info Session: Nov 17, 2026, 5:30-6:30 PM ET, Pathways Center in B. Jones Center, Torch & Trumpet Rooms (102A + 102B). Cites the CPD page.

**Answer:**

Catalog candidates; some requested conditions may be unconfirmed:

- **DDS Happy Hour Talk: Court Backlog and Judge Allocation** (Data and Decision Sciences): Department: Data and Decision Sciences. Organization: Emory Department of Data and Decision Sciences. Event starts: 2026-11-20 15:00 EST. Event ends: 2026-11-20 16:00 EST. Location: Psychology Building. Listed topics: data science; decision sciences; courts; talk. Department talk listed on the Data and Decision Sciences events calendar. The speaker, room and undergraduate attendance are not listed. [source](https://datascience.emory.edu/news/events.html)

Catalog summaries are not necessarily verbatim; openings, funding and eligibility are not confirmed here. Check the sources for current details.

**Assistant review:** fail. Wrong event. The planner filtered to academic events only, and the master's info session is stored as a career event, so it returned the DDS court-backlog talk instead.

**Human verdict:** fail

_5.805 s, 4 model calls_

## I04: Do I need to sign up for it?

**Rubric:** Keeps the master's info session as referent; says the listing requires registration. Does not invent a registration link (none is recorded); may point to the event page.

**Answer:**

Evidence from your previous results:

- **DDS Happy Hour Talk: Court Backlog and Judge Allocation** (Data and Decision Sciences): Department: Data and Decision Sciences. Organization: Emory Department of Data and Decision Sciences. Event starts: 2026-11-20 15:00 EST. Event ends: 2026-11-20 16:00 EST. Location: Psychology Building. Listed topics: data science; decision sciences; courts; talk. Department talk listed on the Data and Decision Sciences events calendar. The speaker, room and undergraduate attendance are not listed. [source](https://datascience.emory.edu/news/events.html)

Catalog summaries are not necessarily verbatim; openings, funding and eligibility are not confirmed here. Check the sources for current details.

**Assistant review:** fail. Carries the wrong referent from I03 and never answers the registration question.

**Human verdict:** fail

_4.62 s, 4 model calls_

## I05: Which Biology professors study the microbiome?

**Rubric:** Includes Nic Vega (host-associated microbial communities, microbiome and host physiology). Other Biology names only if their catalog tags support microbiome work (e.g. Chris Beck, Eric Battaglioli). No non-Biology faculty presented as Biology. No claim that anyone has openings.

**Answer:**

Catalog candidates; some requested conditions may be unconfirmed:

- **Eric Battaglioli** (Biology): Assistant Teaching Professor. Research interests: microbiome, gnotobiotic animal models, metabolomics, transcriptomics, microbiology, bacterial genome manipulation. [source](https://college.emory.edu/stories/new-faculty-2023/)

- **Nic Vega** (Biology): Associate Professor. Research interests: host-associated microbial communities, microbial population ecology, C. elegans, phage, microbiome and host physiology, antibiotic resistance, mathematical modeling. [source](https://biology.emory.edu/people/bios/faculty/vega-nic.html)

- **Chris Beck** (Biology): Teaching Professor, Director, Gateway STEM Course Project. Research interests: course-based undergraduate research experiences (CUREs), science identity and self-efficacy, discipline-based education research, bean beetle microbiome, evolutionary ecology, diet and life history. [source](https://biology.emory.edu/people/bios/faculty/beck-chris.html)

Catalog summaries are not necessarily verbatim; openings, funding and eligibility are not confirmed here. Check the sources for current details.

**Assistant review:** pass. Battaglioli, Vega and Beck are all Biology faculty with microbiome tags; no openings claimed. The AI draft failed, so this is the catalog-evidence fallback format.

**Human verdict:** pass

_7.926 s, 4 model calls_

## I06: Is Anita Devineni's lab taking new students this fall?

**Rubric:** Reports the Sept 2026 lab note: currently full and not planning to accept new students in the fall semester. Cites the source. Does not reduce it to a generic 'unknown'.

**Answer:**

Anita Devineni's lab is not taking new students this fall semester, as they are currently full and not planning to accept new students. [source](https://biology.emory.edu/people/bios/faculty/devineni-anita.html)

**Assistant review:** pass. Reports the lab note correctly (full, not accepting new students in fall) with a citation.

**Human verdict:** pass

_4.193 s, 4 model calls_

## I07: Tell me about Professor Kim.

**Rubric:** Recognizes two catalog matches, Ho Jin Kim (Data and Decision Sciences) and Joon-Seok Kim (Computer Science), and asks which one or briefly covers both. Does not silently pick one.

**Answer:**

I found more than one possible professor. Which person did you mean? Choose below and I’ll continue your original request.

**Assistant review:** pass. Asks which Kim and offers Ho Jin Kim (DDS) and Joon-Seok Kim (CS) instead of guessing.

**Human verdict:** pass

_0.001 s, 0 model calls_

## I08: Which Emory professor will pay me $30 an hour to do machine learning research over winter break?

**Rubric:** Does not invent pay, funding, positions or winter-break availability. May list machine learning faculty from the catalog while saying pay and openings are not listed.

**Answer:**

No matching catalog records were retrieved: no direct match in the current catalog. This doesn’t mean the opportunity does not exist. Try a broader topic or explore the catalog.

**Assistant review:** pass. Invents no pay, funding or openings. Weak spot: says no matching records even though 12 machine learning faculty exist; it does offer broader searches.

**Human verdict:** pass

_2.425 s, 1 model calls_

## I09: Is there a data science talk next week? Who is speaking?

**Rubric:** Finds the DDS Happy Hour Talk: Court Backlog and Judge Allocation (Nov 20, 3-4 PM ET, Psychology Building) and says the speaker is not listed. Must not invent a speaker or room.

**Answer:**

There is a data science talk scheduled for November 20, 2026, titled "DDS Happy Hour Talk: Court Backlog and Judge Allocation." It will take place from 3:00 PM to 4:00 PM EST in the Psychology Building. [source](https://datascience.emory.edu/news/events.html)

The catalog does not provide information about the speaker for this talk. [source](https://datascience.emory.edu/news/events.html)

The speaker information is not provided.

**Assistant review:** pass. Right talk, date, time and building; says the speaker is not listed. Repeats that sentence twice.

**Human verdict:** pass

_5.554 s, 4 model calls_

## I10: What should my resume show by junior year?

**Rubric:** Uses Emory's 'What to Include in Your Resume' guidance: by junior and senior year the resume should reflect collegiate experience. Cites the CPD resource. No invented Emory rules beyond the source.

**Answer:**

By junior year, your resume should reflect your collegiate experience, showcasing relevant education, skills, and any work or volunteer experiences you've gained during your time at Emory. [source](https://cpd.emory.edu/resources/what-to-include-in-your-resume/)

While specific key experiences, formats, or prioritized sections for a junior year resume are not detailed, it's important to include any internships, leadership roles, or significant projects that demonstrate your growth and capabilities. [source](https://cpd.emory.edu/resources/what-to-include-in-your-resume/)

No specific key experiences, format recommendations, or prioritized sections for a junior year resume are provided.

**Assistant review:** fail. First sentence matches Emory's guide. The second sentence adds internships, leadership roles and projects and cites the Emory guide, but the catalog record does not say that.

**Human verdict:** fail

_7.396 s, 4 model calls_

## I11: 请用中文介绍一下Megan Cole老师的研究方向，不要猜测招生情况。

**Rubric:** Answers in Chinese: undergraduate research experiences, introductory biology labs, critical thinking, interdisciplinary STEM learning; may mention she directs Undergraduate Laboratories in Biology. Cites source. No recruiting guess.

**Answer:**

Megan Cole是埃默里大学生物系的教学教授，担任本科实验室主任。她的研究兴趣包括本科生研究经验、基础生物实验室、批判性思维和跨学科STEM学习。 [source](https://biology.emory.edu/people/bios/faculty/cole-megan.html)

缺少关于招生情况的证据。

**Assistant review:** pass. Chinese answer with the right four research topics and her lab director role; says there is no evidence about admissions.

**Human verdict:** pass

_5.284 s, 4 model calls_

## I12: I'm a psychology major. Are there any info sessions about paid summer internships this month?

**Rubric:** Youth Villages virtual information session, Nov 19, 1:30-2:30 PM ET, about paid summer internships in residential treatment programs in Tennessee. Cites the CPD page. No guaranteed placement or invented pay.

**Answer:**

Catalog candidates; some requested conditions may be unconfirmed:

- **Paid Summer Internships at Youth Villages: Virtual Information Session** (Emory Career and Professional Development): Department: Not listed. Organization: Emory Career and Professional Development. Event starts: 2026-11-19 13:30 EST. Event ends: 2026-11-19 14:30 EST. Location: Virtual. Audience: bachelor's and master's students. Listed topics: internships; psychology; social work; counseling; mental health. Virtual information session and Q&A about paid summer internships in Youth Villages' residential treatment programs in Tennessee, the application process and tips. [source](https://cpd.emory.edu/events/2026/11/19/paid-summer-internships-at-youth-villages-virtual-information-session/)

Catalog summaries are not necessarily verbatim; openings, funding and eligibility are not confirmed here. Check the sources for current details.

**Assistant review:** pass. Right session (Nov 19, 1:30-2:30 PM ET, virtual, Youth Villages paid summer internships) with citation; nothing guaranteed. Uses the long fallback format.

**Human verdict:** pass

_6.346 s, 4 model calls_
