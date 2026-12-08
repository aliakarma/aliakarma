<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg" />
  <img src="assets/hero-light.svg" alt="Ali Akarma — AI researcher working on agentic AI that can be checked, secured, and held to account" width="100%" />
</picture>

<p align="center">
  <a href="https://aliakarma.codes"><img src="https://img.shields.io/badge/aliakarma.codes-E8A900?style=for-the-badge&logo=googlechrome&logoColor=08080F" alt="Website" /></a>
  <a href="https://scholar.google.com/citations?user=kQZZJtYAAAAJ&hl=en"><img src="https://img.shields.io/badge/Google%20Scholar-1A1A2E?style=for-the-badge&logo=googlescholar&logoColor=F4C040" alt="Google Scholar" /></a>
  <a href="https://www.linkedin.com/in/aliakarma"><img src="https://img.shields.io/badge/LinkedIn-1A1A2E?style=for-the-badge&logo=linkedin&logoColor=F4C040" alt="LinkedIn" /></a>
  <a href="https://orcid.org/0009-0002-6687-9380"><img src="https://img.shields.io/badge/ORCID-1A1A2E?style=for-the-badge&logo=orcid&logoColor=F4C040" alt="ORCID" /></a>
  <a href="https://aliakarma.codes/Ali_Akarma_CV.pdf"><img src="https://img.shields.io/badge/CV-1A1A2E?style=for-the-badge&logo=readthedocs&logoColor=F4C040" alt="CV (PDF)" /></a>
</p>

I build and test agentic AI systems that can be checked, secured, and held to account. My work covers machine-readable verification and validation (V&V) specifications, governance controls for multi-agent systems, and attacks on, and defenses for, the machine learning that autonomous systems depend on. I am a final-year Information Technology student at the **Islamic University of Madinah** and a research intern at the **AI V&V Lab, KFUPM**.

## `01` / Now

- **Research intern, AI V&V Lab, KFUPM** (since Jun 2026). I'm developing HiVA, a hierarchical multi-agent RL system for wildfire suppression that I'm testing under 16 distribution-shift conditions. I'm also extending [VNVSpec](https://github.com/ai-vnv/vnvspec) with typed governance controls for agentic systems.
- **Dec 2026:** ICIEICT 2026 (Athens), on secure edge–cloud watchlist identification for road surveillance · [arXiv:2612.00106](https://arxiv.org/abs/2612.00106)
- **Nov 2026:** presented *Execution-Bound Authorization for Delegated AI Agents* at ICISC 2026 (Seoul) · [arXiv:2612.00103](https://arxiv.org/abs/2612.00103)
- **Funded:** King Salman Center for Disability Research, grant KSRG-2026-321 (ADAPT and FedAgent-Chain).

## `02` / Research at a glance

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/aliakarma/aliakarma/output/research-dark.svg" />
  <img src="https://raw.githubusercontent.com/aliakarma/aliakarma/output/research-light.svg" alt="27 peer-reviewed papers (17 published, 10 accepted), 5 under review, 168 citations, h-index 9" width="100%" />
</picture>

## `03` / Selected publications

**[Federated Explanations Are a Meta-Analysis: Separating Signal from Noise in Client Disagreement](https://github.com/ai-vnv/FedHetX)**<br>
<sub>`AAAI 2027` · Shows that heterogeneity between federated explainers cannot be identified from single point attributions, and introduces FedHetX to separate signal from noise · [code](https://github.com/ai-vnv/FedHetX)</sub>

**[Integrating High-Level Requirements to Low-Level Tests with Machine-Readable V&V Specifications](https://arxiv.org/abs/2607.17686)**<br>
<sub>`IEEE/SICE SII 2027` · Introduces VNVSpec, which links high-level requirements to the tests that run and produces traceable V&V evidence · [code](https://github.com/ai-vnv/vnvspec)</sub>

**[Privacy Leakage in Federated Learning: Gradient-Based Client Identity Inference and Defenses for Inertial Sensing in Vehicular Edge Networks](https://doi.org/10.1109/VTC2026-Fall68024.2026.11758404)**<br>
<sub>`IEEE VTC2026-Fall` · Federated updates reveal which vehicle sent them with near-perfect accuracy; measures the privacy–utility cost of a clip-then-noise defense · [code](https://github.com/aliakarma/PPFL-Sensors)</sub>

**[Governance-Constrained Agentic AI: Blockchain-Enforced Human Oversight for Safety-Critical Wildfire Monitoring](https://arxiv.org/abs/2604.04265)**<br>
<sub>`ICETAS 2026` · Research Excellence award · Enforces mandatory human authorization as a blockchain state-transition invariant for UAV wildfire monitoring · [code](https://github.com/aliakarma/wildfire-governance-agentic-ai)</sub>

**[EAGF: A Four-Pillar Ethical AI Governance Framework for Trustworthy Cybersecurity in 5G Renewable Energy IoT Systems](https://doi.org/10.1038/s41598-026-63383-5)**<br>
<sub>`Scientific Reports` · Maps the EU AI Act's four pillars to computable engineering metrics across one lifecycle · [code](https://github.com/aliakarma/eagf)</sub>

<sub>Full list with BibTeX: **[aliakarma.codes/research](https://aliakarma.codes/research)** · [Google Scholar](https://scholar.google.com/citations?user=kQZZJtYAAAAJ&hl=en)</sub>

## `04` / Featured systems

<table>
  <tr>
    <td width="50%" valign="top">
      <a href="https://github.com/ai-vnv/vnvspec"><b>VNVSpec</b></a> <sub><code>AI V&amp;V</code></sub><br>
      <sub>Typed, executable V&amp;V specifications with requirement-quality checks and catalogs for ISO/PAS 8800, UL 4600 and the EU AI Act. It verifies itself in CI against 36 requirements and 449 tests. I'm a contributor.</sub>
    </td>
    <td width="50%" valign="top">
      <a href="https://github.com/aliakarma/secure-agent-runtime"><b>Secure Agent Runtime</b></a> <sub><code>Secure AI</code></sub><br>
      <sub>A prompt-injection defense for LangGraph multi-agent systems that works at the orchestration level. It cut attack success from 27.0% to 3.0% on Llama-3.1-8B and from 14.0% to 2.0% on GPT-4o-mini, adding 0.29 s of latency.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="https://github.com/aliakarma/SAS-Shield"><b>SAS-Shield</b></a> <sub><code>Safe autonomy</code></sub><br>
      <sub>A five-layer runtime-assurance stack around a tool-using planning agent that operates an IEEE 14-bus power-system digital twin. It measures how often the safety barriers miss together and how much the system depends on its fallback.</sub>
    </td>
    <td width="50%" valign="top">
      <a href="https://github.com/aliakarma/CivicWorkOS"><b>CivicWorkOS</b></a> <sub><code>Human oversight</code></sub><br>
      <sub>Allocates municipal tasks among people, AI agents and robots while keeping human skills current. It kept 84% of certified practitioners current, against 42% under efficiency-only allocation.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="https://github.com/aliakarma/agentic-dt-study"><b>Agentic Digital Twin</b></a> <sub><code>Accountable autonomy</code></sub><br>
      <sub>Agentic digital twins for smart-city civil infrastructure, with blockchain-anchored audit trails. Across 18,000 simulated incidents, mean detection latency fell from 39,374 s to 3,197 s. (PLoS One)</sub>
    </td>
    <td width="50%" valign="top">
      <a href="https://github.com/aliakarma/fedagent-chain"><b>FedAgent-Chain</b></a> <sub><code>Federated learning</code></sub><br>
      <sub>Combines federated learning, differential privacy and blockchain audit for disability-inclusive hiring. It reached 0.72 mean F1, close to centralized training, and cut disparity by 32.3% (disability category) and 40.3% (work mode). (MDPI Smart Cities)</sub>
    </td>
  </tr>
</table>

## `05` / On GitHub

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/aliakarma/aliakarma/output/github-dark.svg" />
  <img src="https://raw.githubusercontent.com/aliakarma/aliakarma/output/github-light.svg" alt="GitHub contribution summary and the last six months of daily contributions" width="100%" />
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/aliakarma/aliakarma/output/snake-dark.svg" />
  <img src="https://raw.githubusercontent.com/aliakarma/aliakarma/output/snake-light.svg" alt="Animated snake eating the contribution graph" width="100%" />
</picture>

---

<p align="center">
  Open to research collaborations and graduate opportunities in agentic AI, AI verification and validation, and secure, trustworthy AI.<br>
  <a href="mailto:443059463@stu.iu.edu.sa">443059463@stu.iu.edu.sa</a>
</p>

<p align="center"><sub><b>VERIFY · SECURE · GOVERN</b></sub></p>
