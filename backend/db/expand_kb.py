"""
KB Expansion Script — adds common-to-unique student questions
beyond the initial 35 entries seeded by seed_data.py.

Safe to re-run: skips titles that already exist.
"""
import asyncio
import sys
import os
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), ".env"
))

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select as sa_select
from db.database import get_db_context
from models.schemas import KBCategory, KnowledgeBase
from services.embeddings import load_model, embed

# ─────────────────────────────────────────────────────────────────────────────
# NEW KB ENTRIES
# Format: (category_name, department, title, content)
# ─────────────────────────────────────────────────────────────────────────────
NEW_ENTRIES = [

    # ── GENERAL — About SACLI ────────────────────────────────────────────────

    (
        "About SACLI", "GENERAL",
        "Where is SACLI located and what are the office hours?",
        "St. Anne College Lucena, Inc. (SACLI) is located in Lucena City, Quezon Province, Philippines.\n\n"
        "General office hours: Monday to Friday, 8:00 AM – 5:00 PM.\n\n"
        "For specific office hours per department, contact the respective office directly.\n"
        "Main contact numbers: 710-5624 / 0933-862-2338 / 0922-898-5919\n"
        "Admissions Office: sacli.admission@gmail.com | 0985-922-8238"
    ),

    (
        "About SACLI", "GENERAL",
        "What is the academic calendar or school year schedule at SACLI?",
        "SACLI follows the standard Philippine academic calendar:\n\n"
        "• First Semester: typically starts in August, ends in December\n"
        "• Second Semester: typically starts in January, ends in May\n"
        "• Summer Term: May to June (not all programs offer summer classes)\n\n"
        "Exact dates for enrollment, start of classes, midterm exams, final exams, and holidays "
        "are announced each school year. For the current academic calendar, contact:\n"
        "• Registrar's Office: sacli.registrar@gmail.com | 710-5624 local 105\n"
        "• Admissions Office: sacli.admission@gmail.com | 0985-922-8238\n"
        "• SACLI official social media pages for announcements"
    ),

    (
        "About SACLI", "GENERAL",
        "Is SACLI accredited? What recognitions does it have?",
        "St. Anne College Lucena, Inc. (SACLI) is a CHED-recognized higher education institution "
        "in the Philippines. Its programs are regulated and approved by the Commission on Higher Education (CHED) "
        "and the Department of Education (DepEd) for basic education levels.\n\n"
        "Notable achievements:\n"
        "• BS Criminology: 100% board passing rate for three consecutive years, highest in Quezon Province (2018)\n"
        "• BS Hospitality Management: Plaque of Recognition from the Provincial Council of Quezon\n"
        "• BS Tourism Management: consistent champion in Philippine Tourism Competitions\n"
        "• Dentistry: First and Only Dentistry School in Quezon Province\n\n"
        "For specific accreditation details, contact the Admissions Office: sacli.admission@gmail.com"
    ),

    (
        "Student Services", "GENERAL",
        "Does SACLI have a school clinic or health services?",
        "Yes, SACLI has a School Clinic located on the Ground Floor of the Main Building. "
        "The clinic provides basic health services and first aid for students.\n\n"
        "For other student welfare concerns, you may also visit:\n"
        "• Guidance Office — Ground Floor, Main Building\n"
        "• Office of Student Affairs — Ground Floor, Main Building\n\n"
        "Contact the Admissions Office for more information: sacli.admission@gmail.com | 0985-922-8238"
    ),

    (
        "Student Services", "GENERAL",
        "Does SACLI offer online or hybrid classes?",
        "SACLI has implemented online and hybrid learning through its SACLI Online-Hybrid Learning platform, "
        "particularly for the BS Information Technology program and during situations that require flexible delivery.\n\n"
        "The availability of online or hybrid classes per program and semester is announced by each department. "
        "For current class delivery modes, contact the specific department or:\n"
        "• Registrar's Office: sacli.registrar@gmail.com | 710-5624 local 105\n"
        "• Admissions Office: sacli.admission@gmail.com | 0985-922-8238"
    ),

    (
        "Student Services", "GENERAL",
        "Does SACLI have student organizations or extracurricular activities?",
        "Yes, SACLI offers various student organizations and extracurricular activities including:\n\n"
        "• Academic organizations per department (e.g., JPIAN for Accountancy, PICE for Civil Engineering)\n"
        "• Sports teams and competitions\n"
        "• Cultural and performing arts groups (Lyre Band, etc.)\n"
        "• Student government (Office of Student Affairs)\n"
        "• Community service through NSTP (National Service Training Program)\n\n"
        "Students are encouraged to join organizations related to their program for networking, "
        "competitions, and leadership development. Contact the Office of Student Affairs for more details."
    ),

    (
        "Student Services", "GENERAL",
        "Does SACLI have a library?",
        "Yes, SACLI has a library that supports student academic needs.\n\n"
        "Library contact:\n"
        "• Email: librarysacli@sacli.edu.ph\n"
        "• Facebook: SACLI Library\n\n"
        "Contact the library directly for hours, borrowing policies, and available resources."
    ),

    # ── GENERAL — Transferees & Shifting ─────────────────────────────────────

    (
        "Admission Requirements", "HED",
        "Can I transfer to SACLI from another college or university?",
        "Yes, SACLI accepts transferees from other colleges and universities.\n\n"
        "General requirements for transferees:\n"
        "• Transcript of Records (TOR) from your previous school\n"
        "• Certificate of Honorable Dismissal\n"
        "• PSA Birth Certificate\n"
        "• Good Moral Character Certificate\n"
        "• 2x2 ID photos\n\n"
        "Additional steps for transferees:\n"
        "• Credit evaluation at the Registrar's Office to determine which subjects will be credited\n"
        "• Some programs may require a minimum GWA or entrance exam\n"
        "• Mid-year transfer may be possible depending on available slots\n\n"
        "Contact:\n"
        "• Registrar's Office: sacli.registrar@gmail.com | 710-5624 local 105\n"
        "• Admissions Office: sacli.admission@gmail.com | 0985-922-8238"
    ),

    (
        "Enrollment Steps", "HED",
        "How do I shift to a different program or course at SACLI?",
        "If you are currently enrolled at SACLI and want to shift to a different program, the process is:\n\n"
        "1. Talk to your current department's adviser or dean about your intention to shift\n"
        "2. Secure a shifting form from the Registrar's Office\n"
        "3. Get clearance from your current department\n"
        "4. Apply to the new program — the accepting department may evaluate your grades and conduct an interview\n"
        "5. Submit the completed form to the Registrar's Office for processing\n"
        "6. Re-enroll under the new program for the next semester\n\n"
        "Note: Some subjects from your previous program may be credited to the new one. "
        "The number of credited units depends on the programs involved.\n\n"
        "Contact the Registrar's Office: sacli.registrar@gmail.com | 710-5624 local 105"
    ),

    (
        "Enrollment Steps", "HED",
        "Can I take a Leave of Absence (LOA) and come back to SACLI later?",
        "Yes, students can file a Leave of Absence (LOA) and return to SACLI.\n\n"
        "Process:\n"
        "1. Secure an LOA form from the Registrar's Office\n"
        "2. Get signatures from your department, guidance office, and other required offices\n"
        "3. Submit the completed form to the Registrar's Office before the deadline each semester\n\n"
        "To return (re-enroll after LOA):\n"
        "1. Visit the Registrar's Office to process your re-enrollment\n"
        "2. Secure clearances as required\n"
        "3. Enroll for the current semester\n\n"
        "Note: Extended absences (more than 1-2 years) may require re-admission depending on program policies.\n\n"
        "Contact: sacli.registrar@gmail.com | 710-5624 local 105"
    ),

    (
        "Enrollment Steps", "HED",
        "What is the process for a returnee or stop-out student to re-enroll at SACLI?",
        "If you previously studied at SACLI and stopped for a period without filing an LOA, "
        "here is how to return:\n\n"
        "1. Visit the Registrar's Office and explain your situation\n"
        "2. The Registrar will check your academic records and determine your standing\n"
        "3. You may need to apply for re-admission depending on how long you have been away\n"
        "4. Secure all required clearances (library, accounting, discipline)\n"
        "5. Re-enroll for the current or upcoming semester\n\n"
        "Some programs may require you to pass an evaluation or interview before being re-admitted.\n\n"
        "Contact: sacli.registrar@gmail.com | 710-5624 local 105\n"
        "Or visit the Registrar's Office during office hours: Monday–Friday, 8:00 AM – 5:00 PM"
    ),

    # ── GENERAL — Payments & Fees ─────────────────────────────────────────────

    (
        "Tuition and Payment", "GENERAL",
        "Is there a down payment required to enroll at SACLI?",
        "Yes, most enrollment processes at SACLI require an initial down payment or reservation fee "
        "before you are officially enrolled. The exact amount varies by program and level.\n\n"
        "For the specific down payment amount for your chosen program, contact the Accounting Office:\n"
        "• Email: sacli.acctng@gmail.com\n"
        "• Phone: 710-5624 local 103 | 0933-862-2338 | 0922-898-5919\n\n"
        "The Accounting Office can also provide details on installment schedules and payment deadlines."
    ),

    (
        "Tuition and Payment", "GENERAL",
        "What happens if I cannot pay my tuition on time at SACLI?",
        "If you are unable to pay tuition on time, here is what to expect and what to do:\n\n"
        "• There may be a penalty or late payment fee for missed deadlines\n"
        "• Unpaid balances may affect your ability to take exams or access school records\n"
        "• You should contact the Accounting Office as soon as possible to discuss your situation\n\n"
        "The Accounting Office may be able to arrange a payment extension or alternative schedule "
        "depending on your circumstances. If you have a scholarship, coordinate with the Scholarship Office.\n\n"
        "Contact the Accounting Office immediately:\n"
        "• Email: sacli.acctng@gmail.com\n"
        "• Phone: 710-5624 local 103 | 0933-862-2338"
    ),

    (
        "Tuition and Payment", "GENERAL",
        "What is the refund policy if I withdraw from SACLI?",
        "SACLI's refund policy follows CHED guidelines for student withdrawals. Generally:\n\n"
        "• Withdrawal before the start of classes: most fees may be refunded (except non-refundable reservation fees)\n"
        "• Withdrawal within the first few weeks: partial refund depending on the timing\n"
        "• Withdrawal after a certain period: little to no refund on tuition\n\n"
        "For the exact refund schedule and policy, contact the Accounting Office:\n"
        "• Email: sacli.acctng@gmail.com\n"
        "• Phone: 710-5624 local 103 | 0933-862-2338 | 0922-898-5919\n\n"
        "It is important to formally file a withdrawal through the Registrar's Office to be eligible for any refund."
    ),

    (
        "Tuition and Payment", "GENERAL",
        "Does SACLI offer sibling discounts or discounts for children of alumni?",
        "SACLI may offer discounts or special rates for siblings enrolled at the same time, "
        "dependents of faculty/staff, or children of alumni. These vary and are subject to availability.\n\n"
        "For information on available discounts and eligibility:\n"
        "• Contact the Accounting Office: sacli.acctng@gmail.com | 710-5624 local 103\n"
        "• Or the Admissions Office: sacli.admission@gmail.com | 0985-922-8238"
    ),

    # ── GENERAL — Scholarships ────────────────────────────────────────────────

    (
        "Scholarships", "GENERAL",
        "What government scholarships are available for SACLI students?",
        "SACLI students may be eligible for the following government-funded scholarship programs:\n\n"
        "• **TES (Tertiary Education Subsidy)** — CHED grant for financially disadvantaged college students\n"
        "• **TDP (Tulong Dunong Program)** — government financial assistance for college students\n"
        "• **SHS Voucher Program** — for Senior High School students in private schools\n"
        "• **ESC (Education Service Contracting)** — for incoming Grade 11 students from public JHS\n"
        "• **GASTPE** — government assistance for students in private schools\n\n"
        "Eligibility and application processes differ per program. SACLI's Scholarships and Grants Office (SSGO) "
        "can guide you through the application process.\n\n"
        "Contact: sacli.admission@gmail.com | 0985-922-8238\n"
        "Or the Registrar's Office: sacli.registrar@gmail.com | 710-5624 local 105"
    ),

    (
        "Scholarships", "GENERAL",
        "What GWA is required to maintain a scholarship at SACLI?",
        "Scholarship retention requirements at SACLI vary depending on the scholarship type:\n\n"
        "• Academic scholarships typically require maintaining a minimum GWA (commonly 85% or higher, "
        "equivalent to 1.75 or better in some grading systems)\n"
        "• Government-funded scholarships (TES, TDP) have their own retention requirements set by CHED\n"
        "• Institutional grants may have additional conduct and attendance requirements\n\n"
        "The specific GWA requirement for your scholarship will be stated in your scholarship agreement.\n\n"
        "For details, contact SACLI's Scholarships and Grants Office through:\n"
        "• Admissions Office: sacli.admission@gmail.com | 0985-922-8238"
    ),

    (
        "Scholarships", "GENERAL",
        "Can I apply for a scholarship even if I am already enrolled at SACLI?",
        "Yes, currently enrolled students can apply for scholarships — you do not have to apply "
        "only as an incoming student. Many scholarships are open to continuing students.\n\n"
        "To apply:\n"
        "1. Contact SACLI's Scholarships and Grants Office (SSGO) to check currently available scholarships\n"
        "2. Ask about eligibility requirements, deadlines, and required documents\n"
        "3. Submit your application before the deadline\n\n"
        "Contact:\n"
        "• Admissions Office: sacli.admission@gmail.com | 0985-922-8238\n"
        "• Registrar's Office: sacli.registrar@gmail.com | 710-5624 local 105"
    ),

    # ── HED — Specific Programs ───────────────────────────────────────────────

    (
        "Programs Offered", "HED",
        "Tell me about SACLI's Nursing program",
        "SACLI's Bachelor of Science in Nursing (BSN) is offered under the School of Allied Health Sciences (SAHS).\n\n"
        "Key features:\n"
        "• Intensive clinical exposure in: pediatric units, NICU (Neonatal ICU), ICU (Intensive Care Unit), "
        "Delivery Room (DR), and Operating Room (OR)\n"
        "• Goal: produce globally competitive nursing graduates\n"
        "• Strong emphasis on both academic knowledge and hands-on clinical practice\n\n"
        "Career paths: hospital nursing, community health, international nursing opportunities\n\n"
        "Contact:\n"
        "• SAHS: sahs@sacli.edu.ph\n"
        "• Facebook: SACLI School of Allied Health Sciences\n"
        "• Admissions: sacli.admission@gmail.com | 0985-922-8238"
    ),

    (
        "Programs Offered", "HED",
        "What board exams can SACLI graduates take?",
        "SACLI graduates are eligible to take the following licensure/board examinations based on their program:\n\n"
        "• **Nursing** — NLE (Nursing Licensure Examination) by PRC\n"
        "• **Physical Therapy** — PTLE (Physical Therapy Licensure Examination) by PRC\n"
        "• **Medical Technology** — MedTech board exam by PRC\n"
        "• **Midwifery** — Midwifery board exam by PRC\n"
        "• **Dentistry (DMD)** — Dental Licensure Examination by PRC\n"
        "• **Criminology** — Criminologist Licensure Examination by PRC\n"
        "• **Accountancy** — CPA board exam by PRC\n"
        "• **Civil Engineering** — Civil Engineering Licensure Examination by PRC\n"
        "• **Industrial Engineering** — Industrial Engineering board exam by PRC\n"
        "• **Education (BSEd/BEEd)** — LET (Licensure Examination for Teachers) by PRC\n\n"
        "SACLI's Criminology program achieved a 100% board passing rate for three consecutive years.\n\n"
        "For more details on board exam preparation and review programs, contact your respective department."
    ),

    (
        "Programs Offered", "HED",
        "Does SACLI offer an Engineering program?",
        "Yes, SACLI offers two engineering programs under the School of Engineering (SOE):\n\n"
        "• **BS Civil Engineering (BSCE)** — 5-year program covering structural engineering and "
        "construction engineering and management. Uses mathematical principles and science to design "
        "and construct infrastructure.\n\n"
        "• **BS Industrial Engineering (BSIE)** — 5-year program preparing students to become "
        "professional industrial engineers, optimizing complex processes and systems.\n\n"
        "The School of Engineering has well-equipped laboratory facilities and experienced faculty "
        "who guide students in research and practical applications.\n\n"
        "Contact:\n"
        "• Civil Engineering: civilengineeringsacli@gmail.com | Facebook: PICE SACLI Student Chapter\n"
        "• Industrial Engineering: piiesaclisc@gmail.com | Facebook: PIIE SACLI Student Chapter\n"
        "• Admissions: sacli.admission@gmail.com | 0985-922-8238"
    ),

    (
        "Programs Offered", "HED",
        "Does SACLI offer an Education program? What are the majors?",
        "Yes, SACLI offers Education programs under the School of Education, Arts, and Sciences (SEAS):\n\n"
        "• **Bachelor of Secondary Education (BSEd)** — prepares teachers for high school level\n"
        "• **Bachelor of Elementary Education (BEEd)** — prepares teachers for elementary level\n"
        "• **BS Technical Vocational Teacher Education** — Major in Food Service Management\n\n"
        "Features:\n"
        "• Small class sizes for major subjects to ensure personalized instruction\n"
        "• LET (Licensure Examination for Teachers) preparation\n"
        "• Diverse field studies and challenging teaching practice in real classroom settings\n\n"
        "Graduates are eligible to take the LET board exam.\n\n"
        "Contact: seas@sacli.edu.ph | Facebook: SACLI - College of Teacher Education\n"
        "Admissions: sacli.admission@gmail.com | 0985-922-8238"
    ),

    (
        "Programs Offered", "HED",
        "Does SACLI offer an IT or Computer Science program?",
        "SACLI offers a **Bachelor of Science in Information Technology (BSIT)** under the "
        "School of Business, Accountancy, Technology, and Engineering (SBATE).\n\n"
        "Key features:\n"
        "• Curriculum covers software development, networking, database management, and IT systems\n"
        "• Delivered through SACLI's Online-Hybrid Learning platform for flexible, digital learning\n"
        "• Prepares students to become flexible, technologically adept IT professionals\n"
        "• Responsive to the demands of the increasingly digital workplace\n\n"
        "Note: SACLI currently offers BSIT. If you are interested in Computer Science specifically, "
        "contact the admissions office to confirm current program offerings.\n\n"
        "Contact: bsitsacli@sacli.edu.ph | Facebook: JPCS SACLI Chapter\n"
        "Admissions: sacli.admission@gmail.com | 0985-922-8238"
    ),

    # ── SHS — Specific Questions ──────────────────────────────────────────────

    (
        "Programs Offered", "SHS",
        "What is the ABM strand at SACLI and what careers does it lead to?",
        "The **ABM (Accountancy, Business and Management)** strand at SACLI's Senior High School "
        "is designed to prepare students for college programs and careers in business.\n\n"
        "What you'll study: accounting basics, business management, economics, marketing, and entrepreneurship\n\n"
        "Why choose ABM at SACLI:\n"
        "• Exposure to academic competitions in business-related fields\n"
        "• Vibrant student life with business-focused activities\n"
        "• Young, dynamic teaching team\n"
        "• College instructors from SACLI's business department are involved in the learning process\n\n"
        "Career pathways after ABM:\n"
        "• College: BS Accountancy, BS Business Administration, BS Management Accounting, BS Entrepreneurship\n"
        "• Careers: banking, finance, marketing, entrepreneurship, management\n\n"
        "Contact: sacli.admission@gmail.com | 0985-922-8238"
    ),

    (
        "Admission Requirements", "SHS",
        "Can a Grade 10 graduate from a public school enroll in SACLI's Senior High School?",
        "Yes, Grade 10 graduates from public schools are welcome to enroll in SACLI's Senior High School.\n\n"
        "Public school graduates may be eligible for the **SHS Voucher Program** or **ESC (Education Service "
        "Contracting)** which helps cover tuition costs at private schools like SACLI.\n\n"
        "Requirements for incoming Grade 11 (from public school):\n"
        "• Form 138 / Report Card from Grade 10\n"
        "• PSA Birth Certificate\n"
        "• Certificate of Good Moral Character\n"
        "• 2x2 ID photos\n"
        "• ESC/Voucher certificate (if applicable — secure from your previous school)\n\n"
        "Apply online at: https://sacli.edu.ph/admissions/\n"
        "Contact: sacli.admission@gmail.com | 0985-922-8238"
    ),

    # ── IBED — Specific Questions ─────────────────────────────────────────────

    (
        "Admission Requirements", "IBED",
        "What is the minimum age for Kindergarten or Preschool at SACLI?",
        "For Kindergarten at SACLI, children must be at least **5 years old** by the enrollment cutoff date, "
        "following the DepEd K-12 age requirement.\n\n"
        "For Preschool (Nursery/Pre-Kinder), the minimum age is typically **3–4 years old** depending on the level.\n\n"
        "SACLI's Preschool program focuses on:\n"
        "• Reading, writing, and arithmetic fundamentals\n"
        "• Good manners and right conduct (GMRC)\n"
        "• Talent development through play activities\n"
        "• A nurturing, God-loving environment\n\n"
        "For exact age cutoff dates and enrollment schedule, contact the IBED Department:\n"
        "• Email: ibedsacli@sacli.edu.ph\n"
        "• Facebook: SACLI-Integrated Basic Education Department\n"
        "• Registrar's Office: sacli.registrar@gmail.com | 710-5624 local 105"
    ),

    (
        "Admission Requirements", "IBED",
        "Can my child apply to SACLI's Junior High School if they are from a different school?",
        "Yes, students from other schools can apply to SACLI's Junior High School (Grades 7–10).\n\n"
        "Requirements for incoming Grade 7 (transferring from another school):\n"
        "• Form 138 / Report Card from Grade 6\n"
        "• PSA Birth Certificate\n"
        "• Certificate of Good Moral Character from previous school\n"
        "• Certificate of Completion (from elementary)\n"
        "• 2x2 ID photos\n\n"
        "For mid-year transfers or other grade levels, additional documents may be required.\n\n"
        "Apply online: https://sacli.edu.ph/admissions/ (select Apply for BED)\n"
        "Contact: ibedsacli@sacli.edu.ph | Registrar: sacli.registrar@gmail.com | 710-5624 local 105"
    ),

    # ── TESDA — Specific Questions ────────────────────────────────────────────

    (
        "Programs Offered", "TESDA",
        "What TESDA NC II courses does SACLI offer?",
        "SACLI offers TESDA technical-vocational programs leading to National Certifications (NC). "
        "These are competency-based programs regulated by TESDA (Technical Education and Skills Development Authority).\n\n"
        "For the current list of available NC courses (e.g., Food and Beverage Services NC II, "
        "Housekeeping NC II, Computer Hardware Servicing NC II, etc.), contact the SACLI TESDA Office directly — "
        "course offerings are updated regularly.\n\n"
        "Contact:\n"
        "• SACLI TESDA Office: stanne.tesda@gmail.com\n"
        "• Facebook: SACLI Tesda Affairs\n"
        "• Admissions Office: sacli.admission@gmail.com | 0985-922-8238"
    ),

    (
        "Programs Offered", "TESDA",
        "How long are TESDA courses at SACLI and when can I start?",
        "TESDA courses at SACLI vary in duration depending on the program:\n\n"
        "• Short courses typically run from **a few weeks to a few months**\n"
        "• Some programs are offered on a full-time, part-time, or modular schedule\n"
        "• Intakes may happen at different times of the year — not necessarily aligned with the regular school semester\n\n"
        "Upon completion, students undergo TESDA national assessment to earn their National Certificate (NC I or NC II).\n\n"
        "For current schedules, duration, and next intake dates:\n"
        "• SACLI TESDA Office: stanne.tesda@gmail.com\n"
        "• Facebook: SACLI Tesda Affairs"
    ),

    # ── GENERAL — Records & Documents ─────────────────────────────────────────

    (
        "Student Services", "GENERAL",
        "How do I request my Transcript of Records (TOR) or other documents from SACLI?",
        "To request official documents from SACLI (Transcript of Records, Certificate of Enrollment, "
        "Diploma, etc.), follow these steps:\n\n"
        "1. Visit or contact the Registrar's Office\n"
        "2. Fill out a document request form\n"
        "3. Pay the corresponding fee at the Accounting Office\n"
        "4. Wait for the processing period (varies by document type — usually 3–10 working days)\n"
        "5. Claim your document from the Registrar's Office\n\n"
        "Processing times and fees vary per document. Rush requests may incur additional fees.\n\n"
        "Contact the Registrar's Office:\n"
        "• Email: sacli.registrar@gmail.com\n"
        "• Phone: 710-5624 local 105 | 0933-862-2338 | 0922-898-5919\n"
        "• Office hours: Monday–Friday, 8:00 AM – 5:00 PM"
    ),

    (
        "Student Services", "GENERAL",
        "What documents do I need to bring on enrollment day?",
        "On enrollment day at SACLI, you typically need to bring:\n\n"
        "**For new students:**\n"
        "• Original + photocopy of PSA Birth Certificate\n"
        "• Original Form 138 / Report Card (most recent)\n"
        "• Original Certificate of Good Moral Character\n"
        "• 2x2 ID photos (at least 4 copies)\n"
        "• Completed application form (if not done online)\n\n"
        "**Additional for transferees:**\n"
        "• Transcript of Records (TOR)\n"
        "• Certificate of Honorable Dismissal\n\n"
        "**For scholarship applicants:**\n"
        "• Scholarship certificate or voucher (ESC, TES, etc.)\n\n"
        "Always bring both originals and photocopies. Requirements may vary slightly per program, "
        "so confirm with the Registrar's Office before enrollment day.\n\n"
        "Contact: sacli.registrar@gmail.com | 710-5624 local 105"
    ),

    (
        "Student Services", "GENERAL",
        "Is there an entrance exam at SACLI? What does it cover?",
        "SACLI may require an entrance exam depending on the program and level:\n\n"
        "• **College programs**: some programs require an entrance test as part of the admission process. "
        "The exam typically covers verbal, numerical, and abstract reasoning.\n"
        "• **Senior High School**: an assessment or placement test may be required for some strands.\n"
        "• **Basic Education (IBED)**: a readiness assessment may be required for Kindergarten/Preschool applicants.\n\n"
        "Not all programs require an entrance exam. To confirm whether your chosen program requires one:\n\n"
        "Contact:\n"
        "• Admissions Office: sacli.admission@gmail.com | 0985-922-8238\n"
        "• Registrar's Office: sacli.registrar@gmail.com | 710-5624 local 105"
    ),

    (
        "Student Services", "GENERAL",
        "Is there an interview as part of the SACLI admission process?",
        "Some programs at SACLI include an interview as part of the admission screening, "
        "particularly for college programs that assess student readiness, communication skills, or fit.\n\n"
        "The Guidance Office may also conduct a psychological assessment or counseling interview "
        "for certain applicants.\n\n"
        "To find out if your chosen program requires an interview:\n"
        "• Admissions Office: sacli.admission@gmail.com | 0985-922-8238\n"
        "• Registrar's Office: sacli.registrar@gmail.com | 710-5624 local 105"
    ),

    (
        "Student Services", "GENERAL",
        "What if a required document is missing — can I still enroll at SACLI?",
        "In some cases, SACLI may allow conditional enrollment if a document is missing or still being processed. "
        "This means you can enroll but must submit the missing document within a given period.\n\n"
        "Common scenarios:\n"
        "• PSA Birth Certificate still being requested — a local civil registry copy may be accepted temporarily\n"
        "• TOR from previous school still being processed — you may submit a certified true copy of grades\n\n"
        "However, this is handled on a case-by-case basis and is not guaranteed.\n\n"
        "Always coordinate with the Registrar's Office before enrollment day if you have a missing document:\n"
        "• sacli.registrar@gmail.com | 710-5624 local 105"
    ),

    # ── GENERAL — Campus Life ─────────────────────────────────────────────────

    (
        "Student Services", "GENERAL",
        "Does SACLI have a dormitory or student housing?",
        "SACLI does not currently offer on-campus dormitory facilities. Students typically arrange "
        "their own accommodation near the campus in Lucena City.\n\n"
        "For more information about student services and campus life, contact:\n"
        "• Office of Student Affairs: located at the Ground Floor, Main Building\n"
        "• Admissions Office: sacli.admission@gmail.com | 0985-922-8238"
    ),

    (
        "About SACLI", "GENERAL",
        "What are SACLI's mission, vision, and core values?",
        "SACLI's institutional vision, mission, and core values guide its academic and community programs:\n\n"
        "**Vision:** To become the seat of academic excellence and aesthetic transformation towards universityhood.\n\n"
        "**Mission:** SACLI strives to be at the forefront of transformative education with accredited programs and "
        "diversified linkages to transcend lifelong learning through instruction, research, and community involvement.\n\n"
        "**Core Values:**\n"
        "• Culture of Excellence\n"
        "• Competence\n"
        "• Citizenship\n"
        "• Creativity\n\n"
        "SACLI is committed to academic excellence, research, community service, and the holistic development "
        "of its students across all levels — from Preschool to College and Technical-Vocational programs.\n\n"
        "For more information: sacli.admission@gmail.com | https://sacli.edu.ph/mission-vision/"
    ),

    (
        "About SACLI", "GENERAL",
        "What is the history of SACLI and when was it founded?",
        "St. Anne College Lucena, Inc. (SACLI) was founded in March 1986 as a non-stock, non-profit, "
        "and non-sectarian educational institution originally named the St. Anne School of Medical Sciences, "
        "first headed by Dr. Elvira A. Andaman.\n\n"
        "Key milestones:\n"
        "• 1986: Opened on the 3rd floor of St. Anne General Hospital offering Graduate in Midwifery\n"
        "• 1990: Launched the Bachelor of Science in Nursing program\n"
        "• September 6, 1993: Officially renamed to St. Anne College Lucena, Inc. (SACLI) and expanded into "
        "non-paramedical degrees, basic education, and technical-vocational courses along Diversion Road, "
        "Brgy. Gulang-Gulang, Lucena City.\n\n"
        "Website: https://sacli.edu.ph/"
    ),

    (
        "Student Services", "GENERAL",
        "Does SACLI have an online student portal and how do I access it?",
        "Yes! SACLI has an official Student and Enrollment Portal at https://portal.sacli.edu.ph/.\n\n"
        "Through the portal, students and applicants can:\n"
        "• Complete new student registration / pre-registration\n"
        "• View class schedules and grades\n"
        "• Check financial assessments and clearance status\n"
        "• Complete faculty evaluations\n\n"
        "For portal or admissions assistance:\n"
        "• Admissions / CCO: sacli.admission@gmail.com | 0985-922-8238\n"
        "• Registrar's Office: sacli.registrar@gmail.com | (042) 710-5624 local 105"
    ),

    (
        "About SACLI", "GENERAL",
        "What are SACLI's board exam achievements, accreditations, and awards?",
        "SACLI is recognized for strong licensure exam performance, quality accreditation, and national/international awards:\n\n"
        "• Accreditations: CHED-recognized college programs, DepEd-recognized IBED/SHS, PACUCOA quality assurance, "
        "and Bureau of Immigration authorization for foreign students.\n"
        "• Board Exam Milestones: Recorded 100% passing rates in the Nursing Licensure Exam (first-time takers, Feb 2026), "
        "Physical Therapy Licensure Exam (only PT school in Quezon Province to achieve 100%), and Dentistry Licensure Exam "
        "(sole HEI offering Dentistry in Quezon Province).\n"
        "• Hospitality & Culinary Awards: Multi-medalist at Food & Hotel China (FHC Shanghai) and Food & Hotel Asia (FHA Singapore), "
        "and Overall National Champion at the UTHP National Convention.\n"
        "• TESDA: Recognized as an Outstanding Stakeholder Awardee for the Joint Delivery Voucher Program (JDVP).\n\n"
        "More details: https://sacli.edu.ph/"
    ),

    (
        "Admission Requirements", "HED",
        "Does SACLI accept foreign or international students?",
        "Yes, St. Anne College Lucena, Inc. (SACLI) is authorized by the Philippine Bureau of Immigration "
        "to accept foreign / international students.\n\n"
        "For specific visa, student permit, and foreign credential evaluation requirements, please coordinate directly with:\n"
        "• Registrar's Office: sacli.registrar@gmail.com | (042) 710-5624 local 105\n"
        "• Admissions / CCO: sacli.admission@gmail.com | 0985-922-8238"
    ),

    (
        "Campus Facilities", "GENERAL",
        "What campus facilities and library services are available at SACLI?",
        "SACLI's campus along Diversion Road, Brgy. Gulang-Gulang, Lucena City features:\n"
        "• Air-conditioned Main Building classrooms and specialized Computer & Science Laboratories\n"
        "• 2nd-Floor Air-Conditioned Library (Email: librarysacli@sacli.edu.ph) with updated books and research resources\n"
        "• Student Clinic staffed by a school nurse for first aid and medical monitoring\n"
        "• Gymnasium & sports areas for PE, athletics, and institutional events\n"
        "• Campus Chapel, Main Canteen, student locker sections, and College Central Supplies Section (CCSS)\n\n"
        "Trunkline: (042) 710-5624 | https://sacli.edu.ph/"
    ),

]


async def expand():
    print("=" * 60)
    print("ADMIT KB Expansion")
    print("=" * 60)

    print("\nLoading embedding model...")
    try:
        load_model()
        print("  ✓ Model loaded")
    except Exception as e:
        print(f"  ✗ Failed to load model: {e}")
        return

    async with get_db_context() as db:
        # Build category lookup
        result = await db.execute(sa_select(KBCategory))
        cats = result.scalars().all()
        cat_lookup = {(c.name, c.department): c.id for c in cats}

        # Get existing titles to avoid duplicates
        result = await db.execute(sa_select(KnowledgeBase.title))
        existing_titles = {row[0] for row in result.fetchall()}

        inserted = skipped_dup = skipped_no_cat = 0

        for (cat_name, dept, title, content) in NEW_ENTRIES:
            if title in existing_titles:
                skipped_dup += 1
                continue

            cat_id = cat_lookup.get((cat_name, dept))
            if cat_id is None:
                print(f"  ⚠ Category not found: ({cat_name}, {dept}) — skipping '{title[:50]}'")
                skipped_no_cat += 1
                continue

            try:
                embedding = embed(content)
            except Exception as e:
                print(f"  ⚠ Embedding failed for '{title[:50]}': {e}")
                skipped_no_cat += 1
                continue

            db.add(KnowledgeBase(
                category_id=cat_id,
                title=title,
                content=content,
                embedding=embedding,
                is_active=True,
                updated_by=None,
            ))
            inserted += 1

        await db.commit()

    print(f"\n  ✓ Inserted {inserted} new KB entries")
    if skipped_dup:
        print(f"  ⚠ {skipped_dup} already existed (skipped)")
    if skipped_no_cat:
        print(f"  ⚠ {skipped_no_cat} skipped (category not found or embed error)")
    print("\n" + "=" * 60)
    print(f"KB expansion complete. Total new entries: {inserted}")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(expand())
