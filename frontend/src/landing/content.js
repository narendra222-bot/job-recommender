// Text and data shown on the landing page.
import { FileUp, Gauge, Map, Route, ScanSearch, SlidersHorizontal, Trophy } from "lucide-react";

export const IMG = "/img/";
export const TEAM = [["GN", "Guvvala Venkata Narendra"], ["PK", "Pramod Kashyap"], ["HV", "Amminigari Harsha Vardhan"], ["DS", "Devang Singh"], ["RJ", "Rajveer Jain"]];
export const SKILLS = ["Python", "SQL", "React", "Power BI", "Docker", "AWS", "Figma", "Java", "Tableau", "Kubernetes", "TypeScript", "Excel", "pandas", "Node.js"];
export const STEPS = [
  { icon: FileUp, title: "Upload", text: "Drop your resume once. That is the only input we need.", img: "feat-desk",
    points: ["PDF, DOCX, TXT or a photo (JPG/PNG), up to 10 MB", "Two-column layouts are read in the right order", "Saved privately to your account"] },
  { icon: ScanSearch, title: "Read skills", text: "We read every section and pick out the skills you have, the way you wrote them.", img: "login",
    points: ["7,613 known skills with their other names", "Common words are filtered out, so \"Excel\" in a sentence is not a skill", "Finds skills in projects and experience, not only the Skills list"] },
  { icon: Trophy, title: "Rank jobs", text: "11,116 real tech jobs from India, the US and Europe are scored against your profile, and every score shows its reasons.", img: "feat-dashboard",
    points: ["Meaning 45% · Skills 35% · Level 15% · Date 5%", "An AI model re-checks the top jobs", "Fresher-friendly jobs are not pushed down"] },
  { icon: Route, title: "Plan", text: "The skills you are missing, in the order you should learn them, with free links.", img: "cta-mountains",
    points: ["Basics first, using a prerequisite map", "See how many more jobs each skill opens", "67 learning links checked by a script and by hand"] },
];
export const FEATURES = [
  { icon: Gauge, title: "Readiness score", text: "One number per career path: how much of what employers ask for you already have.", to: "dashboard", cta: "See my readiness",
    points: ["A score for each of the 9 career paths", "Skills employers ask for more count for more", "Goes up as you mark skills as learned"] },
  { icon: SlidersHorizontal, title: "What-if skills", text: "Pick a skill and see how many more jobs become a good match if you learn it.", to: "roadmap", cta: "Try the what-if",
    points: ["Tick skills and watch the job count change", "Good match = 50%+ of a job's skills at your level", "Shows the one skill that opens the most jobs"] },
  { icon: ScanSearch, title: "Resume checker", text: "Open any job and see which skills match, which are missing and what to fix first.", to: "jobs", cta: "Check a job",
    points: ["Skill match and resume health side by side", "Finds skills hidden outside your Skills list", "\"Why this job\" in plain words"] },
  { icon: Map, title: "Learning roadmap", text: "Missing skills in the right order, with free resources checked by a script and by hand.", to: "roadmap", cta: "Open my roadmap",
    points: ["Basics first, using a prerequisite map", "Free courses and docs with working links", "Track your progress over time"] },
];
export const FAQ = [
  ["Which resume formats work?", "PDF and DOCX. Two-column resumes work too, because the reader finds the column gap before reading the text."],
  ["Where do the jobs come from?", "From three public job-post datasets: two global ones (CC BY 4.0, 5,116 jobs) and one Indian one from Naukri (6,000 jobs, 3,600 of them entry level), across nine career paths."],
  ["How is the match score made?", "It mixes meaning (how close your resume is to the job text), skill overlap, job level and how recent the post is. Each part is shown, so you can see why a job ranks high."],
  ["Are there jobs for freshers in India?", "Yes. 3,872 of our jobs are entry level, most of them Indian posts from Naukri. On the Jobs page pick \"India + remote\" to see them first."],
  ["Is my resume private?", "Yes. Resumes saved to your account are only visible to you. Nothing is shared with employers."],
  ["Are the learning links really free?", "Most of them. We check every link with a script and by hand, and remove the ones that break."],
];
