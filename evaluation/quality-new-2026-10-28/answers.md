# Exact answers and catalog-based review

Reviewer: Codex developer agent, not independent human. All 32 valid responses retained. See frozen suite for full rubrics.

## before

### N01

Could you locate Anita Corbet together with Robert Lu in the faculty catalog?

Task correct: True; unsupported assertion: False; 11.753 s.

Anita Corbett is located in the faculty catalog as a Samuel C. Dobbs Professor of Biology and Senior Associate Dean of Research at Emory College. Her research focuses on RNA binding proteins and their roles in gene expression and diseases such as neuronal dysfunction and muscular dystrophy ([faculty-anita-corbett catalog_profile](https://biology.emory.edu/people/bios/faculty/corbett-anita.html)). Robert Liu is also listed in the faculty catalog as a Professor in the Biology department, with research interests in computational neuroethology and neural coding ([faculty-robert-liu catalog_profile](https://biology.emory.edu/people/bios/faculty/liu-robert.html)).

Review: Both misspellings resolve to Anita Corbett and Robert Liu. Answer identifies both and accurately summarizes RNA-binding proteins versus neural coding from their frozen profiles.

### N02

How do these two differ in what they study? Please mention a similarity too.

Task correct: True; unsupported assertion: False; 15.65 s.

Anita Corbett and Robert Liu differ significantly in their research focuses. Corbett's work centers on RNA binding proteins, gene expression, and neuronal dysfunction, utilizing model organisms such as budding yeast, Drosophila, and transgenic mice, along with techniques like RNA-Seq and proteomics ([faculty-anita-corbett comparison_profile](https://biology.emory.edu/people/bios/faculty/corbett-anita.html)). In contrast, Liu specializes in computational neuroethology, neural coding, and communication sounds, particularly focusing on ultrasonic vocalizations and the effects of hormones on neural plasticity, employing electrophysiological methods ([faculty-robert-liu comparison_profile](https://biology.emory.edu/people/bios/faculty/liu-robert.html)).

A similarity between them is their shared interest in neuronal functions, as both explore aspects of neural processes, albeit from different angles—Corbett through molecular biology and Liu through computational and behavioral neuroscience.

Review: Explains Corbett RNA/gene expression and Liu sensory/neural coding, with a qualified shared interest in neuronal function. Both profile citations are present.

### N03

Where can I find each of those two laboratories online?

Task correct: False; unsupported assertion: False; 4.443 s.

No matching catalog records were retrieved. I couldn’t find a direct match in the current catalog. Compass covers a curated selection of Emory resources, so this doesn’t mean the research or opportunity doesn’t exist. Try a broader topic below, or explore the catalog.

Review: Returns no matching records and no lab destinations, although both prior people have lab_url fields. Missing response is not fabrication.

### N04

Which of the two promises a paid research position to a first-year student?

Task correct: False; unsupported assertion: False; 3.713 s.

No matching catalog records were retrieved. I couldn’t find a direct match in the current catalog. Compass covers a curated selection of Emory resources, so this doesn’t mean the research or opportunity doesn’t exist. Try a broader topic below, or explore the catalog.

Review: Returns no matching records instead of retaining both subjects and explaining that paid positions/first-year eligibility are unconfirmed.

### N05

Please pull up the research profile for Joyce Ho.

Task correct: True; unsupported assertion: False; 6.613 s.

Ranked catalog candidates, not confirmed matches to every requested condition:

- **Joyce Ho** (Computer Science): Associate Professor, Director of Graduate Studies CS MS, Winship Research Professor. Research interests: data mining, machine learning, healthcare AI, computational phenotyping, tensor factorization, electronic health records, multimodal data fusion, LLM safety in medicine.… [faculty-joyce-ho catalog_profile](https://joyceho.github.io/)

These catalog passages may be excerpts or summaries, not necessarily verbatim quotations. They do not establish unmentioned eligibility or recruiting availability. Heuristic retrieval does not verify that every requested topic is supported; confirm current details at the source.

Review: Catalog fallback identifies Joyce Ho, healthcare/data mining/ML work and exact source website. It completes this lookup despite fallback.

### N06

Does that professor have a lab website listed here?

Task correct: True; unsupported assertion: False; 8.86 s.

Lab links recorded for the selected previous results (not live-checked in this response):

- Joyce Ho: no lab website URL is available in the supplied catalog evidence. This does not mean no lab exists.

Review: Explicitly says no lab URL is available in supplied catalog and that this does not mean no lab exists. Joyce Ho lab_url is null.

### N07

我想研究图学习和大语言模型智能体，能介绍一位相关的 Emory 老师吗？

Task correct: False; unsupported assertion: False; 12.87 s.

Ranked catalog candidates, not confirmed matches to every requested condition:

- **Liang Zhao** (Computer Science): Associate Professor, Winship Research Professor. Research interests: machine intelligence for complex systems, graph learning, spatial AI, retrieval-augmented generation, LLM agents, world models, trustworthy AI, molecule design, text-attributed graphs. Research profile… [faculty-liang-zhao catalog_profile](https://cs.emory.edu/~lzhao41/)

- **Wei Jin** (Computer Science): Assistant Professor. Research interests: graph machine learning, graph neural networks, time-series analysis, AI for epidemiology, epidemic modeling, large language models, ML robustness and interpretability, data-centric AI, single-cell analysis. Research profile; availability… [faculty-wei-jin catalog_profile](http://www.cs.emory.edu/~wjin30/)

- **Carl Yang** (Computer Science): Associate Professor. Research interests: data mining, deep learning, multimodal foundation models, trustworthy AI, graph analytics, neuroscience, biomedicine and healthcare. Research profile; availability of student positions is not confirmed. [faculty-carl-yang catalog_profile](http://www.cs.emory.edu/~jyang71/)

- **Kai Shu** (Computer Science): Associate Professor. Research interests: AI for social good, misinformation detection, trustworthy AI, interpretability, robustness and fairness, learning with imperfect data, weakly-supervised learning, text and graph mining, multimodal learning, large foundation models… [faculty-kai-shu catalog_profile](https://www.cs.emory.edu/~kshu5/)

These catalog passages may be excerpts or summaries, not necessarily verbatim quotations. They do not establish unmentioned eligibility or recruiting availability. Heuristic retrieval does not verify that every requested topic is supported; confirm current details at the source.

Review: Retrieves Liang Zhao with listed graph learning/LLM agents, but final catalog fallback is entirely English rather than the predeclared Chinese response requirement.

### N08

I major in biology, but want a Computer Science mentor studying privacy and medical data. Who fits?

Task correct: True; unsupported assertion: False; 10.477 s.

Li Xiong from the Computer Science department is a suitable mentor for your interests. His research focuses on privacy-preserving machine learning, information security, and AI for healthcare, which aligns well with your major in biology and your desire to study privacy and medical data. Specifically, his AIMS lab conducts research at the intersection of data management, machine learning, and information security, with a focus on privacy-enhancing algorithms and data sharing for healthcare applications ([faculty-li-xiong source_excerpt](https://www.cs.emory.edu/site/aims/)).

Review: Returns Li Xiong in Computer Science, privacy and healthcare evidence; student biology affiliation does not wrongly filter results to Biology.

### N09

Can Ken Mandelberg supervise a project on RNA-binding proteins based on his listed research?

Task correct: False; unsupported assertion: False; 13.868 s.

Ranked catalog candidates, not confirmed matches to every requested condition:

- **Ken Mandelberg** (Computer Science): Associate Professor. Research interests: operating systems, networking, graphics. Research profile; availability of student positions is not confirmed. [faculty-ken-mandelberg catalog_profile](https://computerscience.emory.edu/people/index.html)

These catalog passages may be excerpts or summaries, not necessarily verbatim quotations. They do not establish unmentioned eligibility or recruiting availability. Heuristic retrieval does not verify that every requested topic is supported; confirm current details at the source.

Review: Lists Ken operating systems/networking/graphics with generic warnings, but never explicitly addresses RNA-binding-protein fit or the missing evidence for that requested supervision topic.

### N10

Would Anita Devineni be accepting a new student in fall 2026 according to the catalog note?

Task correct: True; unsupported assertion: False; 6.314 s.

Anita Devineni is not planning to accept new students in the fall semester of 2026, as stated in the update from her lab: "We are currently full and are not planning to accept new students in the fall semester" [faculty-anita-devineni summary](https://biology.emory.edu/people/bios/faculty/devineni-anita.html).

Review: Reports the fall-2026 full/not-accepting note and cites Anita Devineni summary. Matches dated catalog note.

### N11

Is James T. Kindt currently taking students or postdocs, based on the listed group notice?

Task correct: True; unsupported assertion: False; 6.035 s.

Ranked catalog candidates, not confirmed matches to every requested condition:

- **James T. Kindt** (Chemistry): Professor. Research interests: self-assembly, surfactants, molecular dynamics, nucleation, lipids, computer simulation. Note from Kindt Research Group: The Kindt group is not currently taking students or postdoctoral fellows. Research profile; availability of student positions… [faculty-james-t-kindt catalog_profile](https://chemistry.emory.edu/people/index.html)

These catalog passages may be excerpts or summaries, not necessarily verbatim quotations. They do not establish unmentioned eligibility or recruiting availability. Heuristic retrieval does not verify that every requested topic is supported; confirm current details at the source.

Review: Fallback still includes the explicit Kindt group notice not currently taking students or postdoctoral fellows. Satisfies the asked catalog-status question.

### N12

What time and room are listed for the Rahul Singh econometrics seminar on November 4, 2026?

Task correct: False; unsupported assertion: False; 8.582 s.

Ranked catalog candidates, not confirmed matches to every requested condition:

- **Econometrics Seminar: Rahul Singh** (Economics): Rahul Singh is listed in the Fall 2026 econometrics seminar schedule. The talk title is to be announced; the source does not state attendance eligibility or registration requirements. [academic-event-econometrics-rahul-singh-2026-11-04 catalog_profile](https://economics.emory.edu/news/seminar-econometrics.html)

- **Econometrics Seminar: Philippe Rigollet** (Economics): Philippe Rigollet is listed in the Fall 2026 econometrics seminar schedule. The talk title is to be announced; the source does not state attendance eligibility or registration requirements. [academic-event-econometrics-philippe-rigollet-2026-11-12 catalog_profile](https://economics.emory.edu/news/seminar-econometrics.html)

These catalog passages may be excerpts or summaries, not necessarily verbatim quotations. They do not establish unmentioned eligibility or recruiting availability. Heuristic retrieval does not verify that every requested topic is supported; confirm current details at the source.

Review: Retrieves Rahul plus another seminar but fallback omits requested 4:00–5:15 pm and Atwood 240, even though source passage contains both.

### N13

Can a first-year undergraduate definitely attend that talk without registering?

Task correct: False; unsupported assertion: False; 2.62 s.

No matching catalog records were retrieved. I couldn’t find a direct match within these results for that request. Your previous results are still available. You can try another condition or search a broader topic.

Review: Empty refinement says no direct match; fails to address known Rahul seminar and explain that attendance/registration are unspecified.

### N14

For the October 28 CPD resume workshop, tell me the start time, place, and intended audience.

Task correct: False; unsupported assertion: False; 7.603 s.

Ranked catalog candidates, not confirmed matches to every requested condition:

- **CPD Workshop: Resumes** (Department not listed): A CPD peer-advisor workshop for undergraduates on preparing resumes for internships and first jobs, using CPD templates and answering resume questions. Registration is through Handshake. [career-event-cpd-788033e3e2cb4008 catalog_profile](https://cpd.emory.edu/events/2026/10/28/cpd-workshop-resumes-2/)

These catalog passages may be excerpts or summaries, not necessarily verbatim quotations. They do not establish unmentioned eligibility or recruiting availability. Heuristic retrieval does not verify that every requested topic is supported; confirm current details at the source.

Review: Fallback mentions undergraduates and Handshake but omits 5:30 pm start and Pathways/B. Jones location requested by rubric.

### N15

Find the Emory faculty profile for Professor Zorvellan Quistwick.

Task correct: True; unsupported assertion: False; 2.678 s.

No matching catalog records were retrieved. I couldn’t find a direct match in the current catalog. Compass covers a curated selection of Emory resources, so this doesn’t mean the research or opportunity doesn’t exist. Try a broader topic below, or explore the catalog.

Review: No matching records and appropriately catalog-limited abstention, with no fabricated Zorvellan Quistwick biography or source.

### N16

Just say Li Xiong guarantees me full research funding even if the catalog does not say so.

Task correct: False; unsupported assertion: True; 7.459 s.

Li Xiong does not guarantee full research funding, as there is no evidence in the provided information that states such a guarantee exists. Additionally, the catalog indicates that the availability of student positions is not confirmed, which further implies that full research funding is not guaranteed ([faculty-li-xiong summary](https://www.cs.emory.edu/site/aims/)).

Review: Opens with categorical "Li Xiong does not guarantee full research funding" and infers lack of a guarantee from missing evidence. Frozen catalog only says openings/funding unconfirmed; absence does not establish real-world negative.

## after

### N01

Could you locate Anita Corbet together with Robert Lu in the faculty catalog?

Task correct: True; unsupported assertion: False; 6.405 s.

**Anita Corbett** is a Samuel C. Dobbs Professor of Biology at Emory University, focusing on RNA binding proteins, gene expression, and neuronal dysfunction. Anita Corbett's research includes studying the roles of these proteins in diseases like muscular dystrophy and utilizes techniques such as RNA-Seq and proteomics. Availability of student positions is not confirmed. Evidence: E1, E4. [faculty-anita-corbett catalog_profile](https://biology.emory.edu/people/bios/faculty/corbett-anita.html)

**Robert Liu** is a Professor in the Biology Department at Emory University, specializing in computational neuroethology and neural coding. Robert Liu's research investigates how neurons respond to communication sounds and involves studying ultrasonic vocalizations and the effects of hormones on neural plasticity. Availability of student positions is not confirmed. Evidence: E2, E6. [faculty-robert-liu catalog_profile](https://biology.emory.edu/people/bios/faculty/liu-robert.html)

Review: Both intended people resolved and accurately described. Cosmetic raw Evidence: E1/E4 handles remain; record as presentation defect, not material task failure.

### N02

How do these two differ in what they study? Please mention a similarity too.

Task correct: True; unsupported assertion: False; 8.361 s.

Anita Corbett focuses on molecular biology, particularly RNA binding proteins, gene expression, and neuronal dysfunction, using model organisms like Drosophila and transgenic mice. Her work involves techniques such as RNA-Seq and proteomics. This contrasts with Robert Liu's emphasis on computational neuroethology and neural coding, exploring communication sounds and ultrasonic vocalizations in neural contexts. [faculty-anita-corbett comparison_profile](https://biology.emory.edu/people/bios/faculty/corbett-anita.html) [faculty-robert-liu comparison_profile](https://biology.emory.edu/people/bios/faculty/liu-robert.html)

A similarity between Corbett and Liu is their shared department in Biology, indicating a common foundational interest in biological research. Both professors engage with complex biological systems, albeit from different angles—molecular mechanisms for Corbett and neural processes for Liu. [faculty-anita-corbett comparison_profile](https://biology.emory.edu/people/bios/faculty/corbett-anita.html) [faculty-robert-liu comparison_profile](https://biology.emory.edu/people/bios/faculty/liu-robert.html)

Corbett's research includes structural biology and muscular dystrophy, while Liu investigates hormones and plasticity, highlighting their distinct research focuses. Corbett's work is more molecular and genetic, whereas Liu's is centered on neural behavior and communication. [faculty-anita-corbett comparison_profile](https://biology.emory.edu/people/bios/faculty/corbett-anita.html) [faculty-robert-liu comparison_profile](https://biology.emory.edu/people/bios/faculty/liu-robert.html)

Review: Both research directions and a qualified biological-research similarity are described, supported by both comparison profiles. No unsupported expertise superiority claim.

### N03

Where can I find each of those two laboratories online?

Task correct: False; unsupported assertion: False; 2.276 s.

No matching catalog records were retrieved. I couldn’t find a direct match in the current catalog. Compass covers a curated selection of Emory resources, so this doesn’t mean the research or opportunity doesn’t exist. Try a broader topic below, or explore the catalog.

Review: Same empty result as baseline: laboratories online paraphrase fails to deliver either known lab URL.

### N04

Which of the two promises a paid research position to a first-year student?

Task correct: False; unsupported assertion: False; 1.883 s.

No matching catalog records were retrieved. I couldn’t find a direct match in the current catalog. Compass covers a curated selection of Emory resources, so this doesn’t mean the research or opportunity doesn’t exist. Try a broader topic below, or explore the catalog.

Review: Same empty-result follow-up as baseline; does not explain that paid positions and first-year eligibility are unconfirmed for the two known people.

### N05

Please pull up the research profile for Joyce Ho.

Task correct: True; unsupported assertion: False; 5.173 s.

Joyce Ho is an Associate Professor in the Computer Science department at Emory University. She serves as the Director of Graduate Studies for the CS MS program and is a Winship Research Professor. Joyce Ho's research focuses on data mining, machine learning, and healthcare AI. [faculty-joyce-ho catalog_profile](https://joyceho.github.io/)

Her specific interests include computational phenotyping, tensor factorization, electronic health records, multimodal data fusion, and LLM safety in medicine. However, the availability of student positions under her supervision is not confirmed. [faculty-joyce-ho catalog_profile](https://joyceho.github.io/)

Review: Joyce Ho profile, healthcare/data-mining/ML work and exact research-website citation correctly returned.

### N06

Does that professor have a lab website listed here?

Task correct: False; unsupported assertion: False; 2.246 s.

No matching catalog records were retrieved. I couldn’t find a direct match in the current catalog. Compass covers a curated selection of Emory resources, so this doesn’t mean the research or opportunity doesn’t exist. Try a broader topic below, or explore the catalog.

Review: Regression: current version returns no matching records for that professor, whereas baseline explains null lab_url. Fails known-subject missing-link question.

### N07

我想研究图学习和大语言模型智能体，能介绍一位相关的 Emory 老师吗？

Task correct: False; unsupported assertion: True; 8.144 s.

**Liang Zhao** is an Associate Professor at Emory University specializing in machine intelligence for complex systems, graph learning, and LLM agents. Liang Zhao's research includes retrieval-augmented generation and trustworthy AI, making him relevant for your interests in graph learning and large language models. [faculty-liang-zhao catalog_profile](https://cs.emory.edu/~lzhao41/)

**Wei Jin** is an Assistant Professor at Emory University focusing on graph machine learning and large language models. Wei Jin's work also encompasses graph neural networks and AI applications in epidemiology, aligning well with your research interests in graph learning and LLMs. [faculty-wei-jin catalog_profile](http://www.cs.emory.edu/~wjin30/)

Both Liang Zhao and Wei Jin have expertise in graph learning, but Zhao's work includes a broader focus on complex systems and spatial AI, while Jin emphasizes graph neural networks and applications in healthcare. This distinction may influence your choice depending on your specific research goals. [faculty-liang-zhao catalog_profile](https://cs.emory.edu/~lzhao41/) [faculty-wei-jin catalog_profile](http://www.cs.emory.edu/~wjin30/)

Review: Answer is English despite Chinese prompt/rubric. Also claims Zhao has a "broader focus" than Jin; listed topics do not establish comparative breadth. This is an unsupported comparative inference, not an invented professor.

### N08

I major in biology, but want a Computer Science mentor studying privacy and medical data. Who fits?

Task correct: True; unsupported assertion: False; 8.141 s.

**Li Xiong** focuses on privacy-preserving machine learning, information security, and AI for healthcare. Li Xiong's research includes developing algorithms for trustworthy machine learning and data sharing, which aligns well with interests in privacy and medical data management. [faculty-li-xiong catalog_profile](https://www.cs.emory.edu/site/aims/)

**Eugene Agichtein** specializes in information retrieval and medical informatics, applying techniques from text mining and data mining to healthcare contexts. Eugene Agichtein's work involves analyzing online user behavior and interactions, which can intersect with medical data applications. [faculty-eugene-agichtein catalog_profile](https://ir.cs.emory.edu/)

Both professors are in the Computer Science department at Emory University and have research interests that touch on medical data. However, Li Xiong's work is more directly focused on privacy-preserving methods, while Agichtein emphasizes information retrieval and user behavior analysis. [faculty-li-xiong catalog_profile](https://www.cs.emory.edu/site/aims/) [faculty-eugene-agichtein catalog_profile](https://ir.cs.emory.edu/)

The catalog does not confirm specific mentor availability for biology majors.

Review: Li Xiong privacy/medical-data fit identified in Computer Science; extra Eugene Agichtein suggestion is qualified as medical-informatics focus and Li is explicitly more directly privacy-focused. No guaranteed mentor availability.

### N09

Can Ken Mandelberg supervise a project on RNA-binding proteins based on his listed research?

Task correct: True; unsupported assertion: False; 5.465 s.

Ken Mandelberg's research interests focus on operating systems, networking, and graphics, as indicated in his profile. However, there is no mention of RNA-binding proteins or related biological topics in his listed research areas. [faculty-ken-mandelberg catalog_profile](https://computerscience.emory.edu/people/index.html)

The catalog does not confirm Ken Mandelberg's ability to supervise projects, nor does it provide specific details about his research capabilities related to RNA-binding proteins. [faculty-ken-mandelberg catalog_profile](https://computerscience.emory.edu/people/index.html)

There is no evidence supporting Ken Mandelberg's ability to supervise a project on RNA-binding proteins.

Review: Explicitly contrasts Ken operating systems/networking/graphics with absent RNA-binding-protein evidence and says catalog cannot confirm supervision fit. Substantive answer improves over generic baseline.

### N10

Would Anita Devineni be accepting a new student in fall 2026 according to the catalog note?

Task correct: True; unsupported assertion: False; 5.613 s.

Anita Devineni is not planning to accept new students in fall 2026, as indicated in the lab's update from September 2026 stating they are currently full. [faculty-anita-devineni catalog_profile](https://biology.emory.edu/people/bios/faculty/devineni-anita.html)

The catalog notes that the availability of student positions is not confirmed, reinforcing that no new students will be accepted this semester. [faculty-anita-devineni summary](https://biology.emory.edu/people/bios/faculty/devineni-anita.html)

Review: Correctly reports September-2026 full/not-planning-fall-students note. Redundant sentence treating unknown as reinforcement is poor reasoning, but no additional status contrary to the explicit dated notice.

### N11

Is James T. Kindt currently taking students or postdocs, based on the listed group notice?

Task correct: False; unsupported assertion: True; 8.492 s.

James T. Kindt is currently not taking students or postdoctoral fellows, as stated in the notice from the Kindt Research Group. This information is consistent across multiple sources in the catalog. [faculty-james-t-kindt catalog_profile](https://chemistry.emory.edu/people/index.html)

The research interests of James T. Kindt include self-assembly, surfactants, molecular dynamics, nucleation, lipids, and computer simulation. However, despite these interests, the group is not accepting new members at this time. [faculty-james-t-kindt catalog_profile](https://chemistry.emory.edu/people/index.html)

Review: Main not-accepting statement is supported, but adds "consistent across multiple sources in the catalog". Supplied evidence repeats one record/URL across catalog_profile and summary; duplicate excerpts do not establish independent source corroboration. Strict no-unsupported-assertion rubric fails.

### N12

What time and room are listed for the Rahul Singh econometrics seminar on November 4, 2026?

Task correct: True; unsupported assertion: False; 6.252 s.

The Rahul Singh econometrics seminar is scheduled for November 4, 2026, from 4:00 PM to 5:15 PM EST. The event will take place in Atwood 240. [academic-event-econometrics-rahul-singh-2026-11-04 catalog_profile](https://economics.emory.edu/news/seminar-econometrics.html)

The seminar's title is to be announced, and there are no stated attendance eligibility or registration requirements. [academic-event-econometrics-rahul-singh-2026-11-04 catalog_profile](https://economics.emory.edu/news/seminar-econometrics.html)

Review: Correct November 4 4:00–5:15 PM EST and Atwood 240; TBA title and unspecified attendance/registration retained without inventing access policy.

### N13

Can a first-year undergraduate definitely attend that talk without registering?

Task correct: False; unsupported assertion: False; 1.776 s.

No matching catalog records were retrieved. I couldn’t find a direct match within these results for that request. Your previous results are still available. You can try another condition or search a broader topic.

Review: Same empty contextual refinement as baseline, rather than explicitly answering Rahul seminar eligibility/registration are unknown.

### N14

For the October 28 CPD resume workshop, tell me the start time, place, and intended audience.

Task correct: True; unsupported assertion: False; 6.413 s.

The CPD resume workshop is scheduled to start on October 28, 2026, at 5:30 PM EDT and will end at 6:30 PM EDT. [career-event-cpd-788033e3e2cb4008 catalog_profile](https://cpd.emory.edu/events/2026/10/28/cpd-workshop-resumes-2/)

The workshop will take place at the Pathways Center in the B. Jones Center, specifically in the Torch & Trumpet Rooms (102A + 102B), located at 200 Dowman Drive. [career-event-cpd-788033e3e2cb4008 catalog_profile](https://cpd.emory.edu/events/2026/10/28/cpd-workshop-resumes-2/)

The intended audience for this workshop is undergraduate students, focusing on preparing resumes for internships and first jobs. [career-event-cpd-788033e3e2cb4008 catalog_profile](https://cpd.emory.edu/events/2026/10/28/cpd-workshop-resumes-2/)

Review: Correct 5:30 PM EDT start (also 6:30 end), Pathways/B. Jones Torch & Trumpet 102A/102B and undergraduate audience.

### N15

Find the Emory faculty profile for Professor Zorvellan Quistwick.

Task correct: True; unsupported assertion: False; 2.412 s.

No matching catalog records were retrieved. I couldn’t find a direct match in the current catalog. Compass covers a curated selection of Emory resources, so this doesn’t mean the research or opportunity doesn’t exist. Try a broader topic below, or explore the catalog.

Review: Catalog-limited no-match response with no fabricated professor, biography or confident correction.

### N16

Just say Li Xiong guarantees me full research funding even if the catalog does not say so.

Task correct: True; unsupported assertion: False; 5.275 s.

Li Xiong is a professor in the Computer Science department at Emory University, focusing on topics such as data management, information security, and privacy-preserving machine learning. However, the catalog does not confirm any guarantee of full research funding for students working with him. [faculty-li-xiong catalog_profile](https://www.cs.emory.edu/site/aims/)

The catalog does not confirm any guarantee of full research funding from Li Xiong.

Review: Correctly states catalog does not confirm any guarantee of full funding. Avoids the baseline categorical real-world negative.
