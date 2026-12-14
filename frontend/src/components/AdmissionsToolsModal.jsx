/**
 * AdmissionsToolsModal - SACLI-exclusive interactive tools:
 * 1. Dynamic Enrollment Checklist & Roadmap
 * 2. Tuition & Scholarship Eligibility Estimator
 * 3. Program / Strand Matcher Quiz
 * 4. Client-Side Document Pre-Screener (zero server upload, R.A. 10173 safe)
 */
import { useState, useEffect } from 'react';

const CHECKLIST_DATA = {
  HED: {
    Freshman: [
      'Original Form 138 (Grade 12 Report Card)',
      'Original Certificate of Good Moral Character',
      'PSA Birth Certificate (Photocopy)',
      '2x2 ID Photos (White background)',
      'Accomplished SACLI Application Form (Registrar / Admissions)',
    ],
    Transferee: [
      'Official Transcript of Records (TOR) / Copy of Grades',
      'Honorable Dismissal / Transfer Credential',
      'Certificate of Good Moral Character',
      'PSA Birth Certificate (Photocopy)',
      'Credit Evaluation with Dean / Department Chair',
    ],
    Returnee: [
      'Student Clearance from Previous Term (Accounting, Library, Discipline)',
      'Re-admission Slip from Registrar’s Office',
      'Subject Enlistment Form with Program Adviser',
    ],
    ALS: [
      'ALS Accreditation & Equivalency (A&E) Certificate / Diploma',
      'Certificate of Rating (COR)',
      'PSA Birth Certificate (Photocopy)',
      'Certificate of Good Moral Character / Barangay Clearance',
    ],
  },
  SHS: {
    Freshman: [
      'Original Grade 10 Report Card (Form 138)',
      'Junior High School Completion Certificate',
      'ESC Certificate / QVR Voucher (if applicable)',
      'PSA Birth Certificate (Photocopy)',
      'Certificate of Good Moral Character',
    ],
    Transferee: [
      'Form 138 / Report Card from previous SHS',
      'Form 137 (SF10) Request / Transfer Credential',
      'PSA Birth Certificate & Good Moral Certificate',
    ],
    Returnee: ['Previous Term Clearance', 'Registrar Re-admission Slip'],
    ALS: ['ALS Junior High A&E Certificate', 'PSA Birth Certificate', 'Good Moral Certificate'],
  },
  IBED: {
    Freshman: [
      'Original Report Card (SF9 / Form 138)',
      'PSA Birth Certificate (Photocopy)',
      'Certificate of Good Moral Character (for incoming Grades 2–10)',
      '2x2 ID Photos',
    ],
    Transferee: [
      'Report Card (SF9) & Learner Permanent Record (SF10)',
      'PSA Birth Certificate',
      'Certificate of Good Moral Character',
    ],
    Returnee: ['Previous Year Clearance', 'Registrar Confirmation'],
    ALS: ['Assessment / Placement Evaluation with IBED Principal'],
  },
  TESDA: {
    Freshman: [
      'Form 138 / High School Diploma or ALS Certificate',
      'PSA Birth Certificate (Photocopy)',
      '1x1 and 2x2 ID Photos',
      'NCAE Result (if available) & TESDA Learner Profile Form',
    ],
    Transferee: ['Training / Competency Records', 'PSA Birth Certificate', 'Valid ID'],
    Returnee: ['Previous Training Clearance', 'TESDA Coordinator Endorsement'],
    ALS: ['ALS Certificate / Diploma', 'PSA Birth Certificate', 'TESDA Learner Profile'],
  },
};

const TUITION_ESTIMATES = {
  IBED: { label: 'IBED (Elementary / JHS)', base: 18500, misc: 4500 },
  SHS: { label: 'Senior High School (SHS)', base: 21000, misc: 5000 },
  HED: { label: 'College / HED (Per Semester)', base: 24500, misc: 6500 },
  TESDA: { label: 'TESDA Tech-Voc Program', base: 14000, misc: 3000 },
};

const PROGRAM_RECOMMENDATIONS = {
  healthcare: {
    shs: 'STEM (Science, Technology, Engineering, and Mathematics)',
    hed: 'BS Nursing / BS Medical Technology / BS Radiologic Technology',
    reason: 'Strong fit for clinical, science, and patient-care careers.',
  },
  tech: {
    shs: 'STEM or TVL-ICT (Information & Communications Technology)',
    hed: 'BS Information Technology / BS Computer Science',
    reason: 'Ideal for software development, AI, networking, and systems design.',
  },
  business: {
    shs: 'ABM (Accountancy, Business, and Management)',
    hed: 'BS Accountancy / BS Business Administration',
    reason: 'Best suited for finance, entrepreneurship, management, and corporate roles.',
  },
  education: {
    shs: 'HUMSS (Humanities and Social Sciences)',
    hed: 'Bachelor of Elementary / Secondary Education / BS Psychology',
    reason: 'Great match for teaching, counseling, communication, and community leadership.',
  },
  skills: {
    shs: 'TVL Track (Home Economics / Industrial Arts / ICT)',
    hed: 'TESDA National Certificate (NC II) Short Courses',
    reason: 'Hands-on, job-ready technical and hospitality certifications.',
  },
};

const AdmissionsToolsModal = ({ isOpen, onClose, onAskAdmit, defaultLevel = 'HED' }) => {
  const [activeTool, setActiveTool] = useState('checklist');

  // Checklist state
  const [level, setLevel] = useState(defaultLevel);
  const [applicantType, setApplicantType] = useState('Freshman');
  const [checkedItems, setCheckedItems] = useState({});

  // Estimator state
  const [estLevel, setEstLevel] = useState(defaultLevel);

  useEffect(() => {
    if (defaultLevel) {
      setLevel(defaultLevel);
      setEstLevel(defaultLevel);
    }
  }, [defaultLevel]);
  const [payMode, setPayMode] = useState('installment');
  const [gwa, setGwa] = useState('90');
  const [hasVoucher, setHasVoucher] = useState(false);

  // Matcher state
  const [interest, setInterest] = useState('tech');

  // Document Pre-screener state
  const [docType, setDocType] = useState('Form 138 (Report Card)');
  const [docAnalysis, setDocAnalysis] = useState(null);

  if (!isOpen) return null;

  const items = CHECKLIST_DATA[level]?.[applicantType] || [];
  const completedCount = items.filter((_, i) => checkedItems[`${level}-${applicantType}-${i}`]).length;

  const toggleItem = (idx) => {
    const key = `${level}-${applicantType}-${idx}`;
    setCheckedItems((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  // Estimator calculation
  const est = TUITION_ESTIMATES[estLevel];
  const gross = est.base + est.misc;
  const gwaNum = parseFloat(gwa) || 0;
  let discountRate = 0;
  const eligibleScholarships = [];
  if (gwaNum >= 95) {
    discountRate += 0.5;
    eligibleScholarships.push('Academic Excellence Scholarship (up to 50% tuition)');
  } else if (gwaNum >= 90) {
    discountRate += 0.25;
    eligibleScholarships.push('Academic Merit Grant (up to 25% tuition)');
  }
  if (payMode === 'cash') {
    discountRate += 0.05;
    eligibleScholarships.push('Full-Cash Early Payment Discount (5%)');
  }
  if (hasVoucher && (estLevel === 'SHS' || estLevel === 'HED')) {
    eligibleScholarships.push(estLevel === 'SHS' ? 'DepEd SHS Voucher / ESC Grant' : 'CHED TDP / TES Financial Assistance');
  }
  const discountAmount = Math.round(est.base * Math.min(discountRate, 0.75));
  const netTotal = Math.max(0, gross - discountAmount);
  const perInstallment = Math.round(netTotal / 4);

  // Client-side image quality & metadata pre-screener (R.A. 10173 safe — never leaves browser)
  const handleFileCheck = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const isPdf = file.type === 'application/pdf';
    if (isPdf) {
      setDocAnalysis({
        fileName: file.name,
        sizeKB: Math.round(file.size / 1024),
        status: file.size > 15 * 1024 ? 'pass' : 'warn',
        checks: [
          { label: 'File Format', ok: true, detail: 'PDF document detected' },
          { label: 'File Size', ok: file.size <= 10 * 1024 * 1024, detail: `${Math.round(file.size / 1024)} KB` },
          { label: 'Privacy Guarantee', ok: true, detail: 'Checked locally in browser — not uploaded' },
        ],
        summary: `Ready to bring/submit as your ${docType}. Ensure all pages and school seals are clearly visible.`,
      });
      return;
    }

    const reader = new FileReader();
    reader.onload = (ev) => {
      const img = new Image();
      img.onload = () => {
        const canvas = document.createElement('canvas');
        const w = Math.min(img.width, 300);
        const h = Math.round((img.height / img.width) * w) || 1;
        canvas.width = w;
        canvas.height = h;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(img, 0, 0, w, h);
        const data = ctx.getImageData(0, 0, w, h).data;

        let totalLuma = 0;
        for (let i = 0; i < data.length; i += 4) {
          totalLuma += 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2];
        }
        const avgBrightness = totalLuma / (data.length / 4);
        const goodRes = img.width >= 600 && img.height >= 600;
        const goodLight = avgBrightness >= 70 && avgBrightness <= 245;

        setDocAnalysis({
          fileName: file.name,
          sizeKB: Math.round(file.size / 1024),
          status: goodRes && goodLight ? 'pass' : 'warn',
          checks: [
            { label: 'Resolution', ok: goodRes, detail: `${img.width}×${img.height}px (${goodRes ? 'Clear' : 'Low res — retake closer'})` },
            { label: 'Lighting / Brightness', ok: goodLight, detail: goodLight ? 'Well-lit & legible' : 'Too dark or overexposed' },
            { label: 'Privacy Guarantee', ok: true, detail: 'Processed locally in your browser (R.A. 10173)' },
          ],
          summary: goodRes && goodLight
            ? `Your ${docType} image looks clear and ready for Registrar verification.`
            : `Please retake a brighter, higher-resolution photo of your ${docType} so text and stamps are readable.`,
        });
      };
      img.src = ev.target.result;
    };
    reader.readAsDataURL(file);
  };

  const askAndClose = (question) => {
    onAskAdmit?.(question);
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
      <div className="w-full max-w-2xl max-h-[90vh] flex flex-col rounded-2xl bg-slate-900 border border-white/20 text-white shadow-2xl overflow-hidden">
        {/* Modal Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-white/10 bg-black/30">
          <div>
            <h2 className="text-lg font-bold">
              SACLI Admissions Copilot Tools
            </h2>
            <p className="text-xs text-white/50">Interactive checklist, tuition estimator, course matcher &amp; document check</p>
          </div>
          <button
            onClick={onClose}
            className="w-8 h-8 rounded-full hover:bg-white/10 flex items-center justify-center text-white/60 hover:text-white"
            aria-label="Close tools"
          >
            ✕
          </button>
        </div>

        {/* Tool Tabs */}
        <div className="flex flex-wrap gap-1 px-4 pt-3 border-b border-white/10 bg-black/20">
          {[
            { id: 'checklist', label: 'Checklist' },
            { id: 'estimator', label: 'Tuition & Aid' },
            { id: 'matcher', label: 'Course Matcher' },
            { id: 'screener', label: 'Doc Check' },
          ].map((t) => (
            <button
              key={t.id}
              onClick={() => setActiveTool(t.id)}
              className={`px-3 py-2 text-xs font-semibold rounded-t-lg transition-colors ${
                activeTool === t.id
                  ? 'bg-yellow-500/20 text-yellow-300 border-b-2 border-yellow-400'
                  : 'text-white/60 hover:text-white'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {/* 1. CHECKLIST */}
          {activeTool === 'checklist' && (
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs text-white/60 mb-1">Department / Level</label>
                  <select
                    value={level}
                    onChange={(e) => setLevel(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-white/10 border border-white/20 text-sm text-white"
                  >
                    <option value="HED" className="bg-slate-900">HED (College)</option>
                    <option value="SHS" className="bg-slate-900">SHS (Senior High)</option>
                    <option value="IBED" className="bg-slate-900">IBED (Elem / JHS)</option>
                    <option value="TESDA" className="bg-slate-900">TESDA (Tech-Voc)</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs text-white/60 mb-1">Applicant Type</label>
                  <select
                    value={applicantType}
                    onChange={(e) => setApplicantType(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-white/10 border border-white/20 text-sm text-white"
                  >
                    <option value="Freshman" className="bg-slate-900">New / Freshman</option>
                    <option value="Transferee" className="bg-slate-900">Transferee</option>
                    <option value="Returnee" className="bg-slate-900">Returnee / Continuing</option>
                    <option value="ALS" className="bg-slate-900">ALS Completer</option>
                  </select>
                </div>
              </div>

              <div className="bg-white/5 border border-white/10 rounded-xl p-4">
                <div className="flex justify-between items-center mb-2">
                  <span className="text-sm font-semibold">Required Documents &amp; Steps</span>
                  <span className="text-xs text-yellow-300">{completedCount}/{items.length} ready</span>
                </div>
                <div className="w-full h-1.5 bg-white/10 rounded-full mb-3 overflow-hidden">
                  <div
                    className="h-full bg-yellow-400 transition-all"
                    style={{ width: `${items.length ? (completedCount / items.length) * 100 : 0}%` }}
                  />
                </div>
                <div className="space-y-2">
                  {items.map((item, idx) => {
                    const checked = !!checkedItems[`${level}-${applicantType}-${idx}`];
                    return (
                      <label
                        key={idx}
                        className="flex items-start gap-2.5 text-sm cursor-pointer hover:bg-white/5 p-1.5 rounded-lg"
                      >
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() => toggleItem(idx)}
                          className="mt-1 accent-yellow-400"
                        />
                        <span className={checked ? 'line-through text-white/40' : 'text-white/90'}>{item}</span>
                      </label>
                    );
                  })}
                </div>
              </div>

              <button
                onClick={() => askAndClose(`What are the exact ${level} admission requirements and enrollment steps for a ${applicantType} at SACLI?`)}
                className="w-full py-2.5 rounded-xl bg-yellow-500/20 hover:bg-yellow-500/30 border border-yellow-400/40 text-yellow-200 text-sm font-semibold transition"
              >
                Ask ADMIT to verify {level} {applicantType} details →
              </button>
            </div>
          )}

          {/* 2. TUITION & SCHOLARSHIP ESTIMATOR */}
          {activeTool === 'estimator' && (
            <div className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs text-white/60 mb-1">Academic Level</label>
                  <select
                    value={estLevel}
                    onChange={(e) => setEstLevel(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-white/10 border border-white/20 text-sm text-white"
                  >
                    {Object.entries(TUITION_ESTIMATES).map(([k, v]) => (
                      <option key={k} value={k} className="bg-slate-900">{v.label}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs text-white/60 mb-1">Payment Mode</label>
                  <select
                    value={payMode}
                    onChange={(e) => setPayMode(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-white/10 border border-white/20 text-sm text-white"
                  >
                    <option value="installment" className="bg-slate-900">Installment (4 terms)</option>
                    <option value="cash" className="bg-slate-900">Full Cash (5% off)</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs text-white/60 mb-1">Previous GWA (%)</label>
                  <input
                    type="number"
                    min="75"
                    max="100"
                    value={gwa}
                    onChange={(e) => setGwa(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-white/10 border border-white/20 text-sm text-white"
                  />
                </div>
              </div>

              <label className="flex items-center gap-2 text-xs text-white/80 cursor-pointer">
                <input
                  type="checkbox"
                  checked={hasVoucher}
                  onChange={(e) => setHasVoucher(e.target.checked)}
                  className="accent-yellow-400"
                />
                I have / plan to apply for DepEd ESC, SHS Voucher, or CHED TES/TDP
              </label>

              <div className="bg-white/5 border border-white/10 rounded-xl p-4 space-y-2">
                <div className="flex justify-between text-sm">
                  <span className="text-white/60">Estimated Tuition + Misc (Sample)</span>
                  <span>₱{gross.toLocaleString()}</span>
                </div>
                <div className="flex justify-between text-sm text-green-300">
                  <span>Estimated Merit / Cash Discount</span>
                  <span>- ₱{discountAmount.toLocaleString()}</span>
                </div>
                <div className="border-t border-white/10 pt-2 flex justify-between font-bold text-base text-yellow-300">
                  <span>Estimated Net Total</span>
                  <span>₱{netTotal.toLocaleString()}</span>
                </div>
                {payMode === 'installment' && (
                  <p className="text-xs text-white/60">
                    Approx. ₱{perInstallment.toLocaleString()} per grading/exam period (4 installments).
                  </p>
                )}
                {eligibleScholarships.length > 0 && (
                  <div className="pt-2">
                    <div className="text-xs text-white/50 mb-1">Potentially Eligible Programs:</div>
                    <ul className="text-xs text-green-200 list-disc list-inside space-y-0.5">
                      {eligibleScholarships.map((s, i) => <li key={i}>{s}</li>)}
                    </ul>
                  </div>
                )}
                <p className="text-[11px] text-white/40 pt-1">
                  * Note: Indicative estimate only. Official assessment is issued by the SACLI Accounting / Scholarship Office.
                </p>
              </div>

              <button
                onClick={() => askAndClose(`What are the official tuition fees, payment schemes, and scholarship requirements for ${est.label} at SACLI?`)}
                className="w-full py-2.5 rounded-xl bg-yellow-500/20 hover:bg-yellow-500/30 border border-yellow-400/40 text-yellow-200 text-sm font-semibold transition"
              >
                Ask ADMIT for official {estLevel} fees &amp; scholarships →
              </button>
            </div>
          )}

          {/* 3. PROGRAM / STRAND MATCHER */}
          {activeTool === 'matcher' && (
            <div className="space-y-4">
              <div>
                <label className="block text-xs text-white/60 mb-2">Which field excites you the most?</label>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {[
                    { id: 'tech', label: 'Software, IT & Computing' },
                    { id: 'healthcare', label: 'Healthcare & Sciences' },
                    { id: 'business', label: 'Business, Finance & Accounting' },
                    { id: 'education', label: 'Teaching, Psych & Humanities' },
                    { id: 'skills', label: 'Hands-on Tech-Voc / TESDA' },
                  ].map((opt) => (
                    <button
                      key={opt.id}
                      onClick={() => setInterest(opt.id)}
                      className={`text-left px-3 py-2.5 rounded-xl border text-sm transition ${
                        interest === opt.id
                          ? 'bg-yellow-500/20 border-yellow-400 text-yellow-200'
                          : 'bg-white/5 border-white/10 text-white/80 hover:bg-white/10'
                      }`}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>

              {PROGRAM_RECOMMENDATIONS[interest] && (
                <div className="bg-white/5 border border-white/10 rounded-xl p-4 space-y-2">
                  <div className="text-xs uppercase tracking-wider text-yellow-300 font-semibold">Recommended SACLI Pathways</div>
                  <div className="text-sm"><span className="text-white/60">SHS Strand:</span> <strong>{PROGRAM_RECOMMENDATIONS[interest].shs}</strong></div>
                  <div className="text-sm"><span className="text-white/60">College / TESDA:</span> <strong>{PROGRAM_RECOMMENDATIONS[interest].hed}</strong></div>
                  <p className="text-xs text-white/70">{PROGRAM_RECOMMENDATIONS[interest].reason}</p>
                </div>
              )}

              <button
                onClick={() => askAndClose(`Tell me about SACLI's ${PROGRAM_RECOMMENDATIONS[interest].hed} and ${PROGRAM_RECOMMENDATIONS[interest].shs} programs.`)}
                className="w-full py-2.5 rounded-xl bg-yellow-500/20 hover:bg-yellow-500/30 border border-yellow-400/40 text-yellow-200 text-sm font-semibold transition"
              >
                Ask ADMIT about these programs →
              </button>
            </div>
          )}

          {/* 4. CLIENT-SIDE DOCUMENT PRE-SCREENER */}
          {activeTool === 'screener' && (
            <div className="space-y-4">
              <div className="bg-blue-500/10 border border-blue-400/30 rounded-xl p-3 text-xs text-blue-200">
                <strong>Privacy First (R.A. 10173):</strong> Your document is inspected locally in your browser for clarity and format. No file is uploaded or saved on our servers.
              </div>

              <div>
                <label className="block text-xs text-white/60 mb-1">Document Type to Check</label>
                <select
                  value={docType}
                  onChange={(e) => setDocType(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg bg-white/10 border border-white/20 text-sm text-white"
                >
                  <option className="bg-slate-900">Form 138 (Report Card)</option>
                  <option className="bg-slate-900">PSA Birth Certificate</option>
                  <option className="bg-slate-900">Certificate of Good Moral Character</option>
                  <option className="bg-slate-900">Official Transcript of Records (TOR)</option>
                </select>
              </div>

              <label className="block border-2 border-dashed border-white/20 hover:border-yellow-400/50 rounded-xl p-6 text-center cursor-pointer transition">
                <input
                  type="file"
                  accept="image/*,application/pdf"
                  onChange={handleFileCheck}
                  className="hidden"
                />
                <div className="text-sm font-medium">Click to select a photo or PDF of your {docType}</div>
                <div className="text-xs text-white/50 mt-1">Checks resolution, brightness &amp; readiness locally</div>
              </label>

              {docAnalysis && (
                <div className="bg-white/5 border border-white/10 rounded-xl p-4 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-semibold truncate">{docAnalysis.fileName}</span>
                    <span className={`text-xs px-2 py-0.5 rounded-full ${
                      docAnalysis.status === 'pass' ? 'bg-green-500/20 text-green-300' : 'bg-yellow-500/20 text-yellow-300'
                    }`}>
                      {docAnalysis.status === 'pass' ? '✓ Ready' : '⚠ Needs Check'}
                    </span>
                  </div>
                  <div className="space-y-1">
                    {docAnalysis.checks.map((c, i) => (
                      <div key={i} className="flex justify-between text-xs">
                        <span className="text-white/60">{c.label}</span>
                        <span className={c.ok ? 'text-green-300' : 'text-yellow-300'}>
                          {c.ok ? '✓' : '⚠'} {c.detail}
                        </span>
                      </div>
                    ))}
                  </div>
                  <p className="text-xs text-white/80 pt-1">{docAnalysis.summary}</p>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default AdmissionsToolsModal;
