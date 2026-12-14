/**
 * HomePage - Primary landing page for ADMIT with top nav,
 * 4-step E2E admissions journey, and deep-linked quick-start cards.
 */
import TransitionLink from '../components/TransitionLink';
import { useAuth } from '../context/AuthContext';

const LEVEL_LABELS = {
  preschool: 'Preschool (IBED)',
  elementary: 'Elementary (IBED)',
  junior_high: 'Junior High (IBED)',
  senior_high: 'Senior High (SHS)',
  college: 'College (HED)',
};

const HomePage = () => {
  const { user, logout, isAuthenticated } = useAuth();

  const quickInfoCards = [
    {
      title: 'Admission Requirements',
      desc: 'Check required documents for IBED, Senior High, College, or TESDA.',
      topic: 'What are the admission requirements for SACLI?',
      badge: 'Requirements',
    },
    {
      title: 'Enrollment Steps',
      desc: 'Follow the step-by-step SACLI enrollment and portal workflow.',
      topic: 'What are the steps to enroll at SACLI?',
      badge: 'Process',
    },
    {
      title: 'Scholarships & Aid',
      desc: 'Explore academic merit grants, ESC vouchers, and CHED assistance.',
      topic: 'What scholarships and financial assistance are available at SACLI?',
      badge: 'Financial Aid',
    },
    {
      title: 'Contact & Offices',
      desc: 'Reach Registrar, Accounting, Scholarship, or Admissions directly.',
      topic: 'How can I contact SACLI admissions, registrar, and accounting offices?',
      badge: 'Support',
    },
  ];

  const journeySteps = [
    { step: '01', title: 'Select Your Level', desc: 'Sign in and pick IBED, SHS, or College to tailor ADMIT.' },
    { step: '02', title: 'Ask ADMIT (AI)', desc: 'Get verified, source-cited answers in English or Taglish.' },
    { step: '03', title: 'Use Copilot Tools', desc: 'Tick off your checklist, estimate tuition, and pre-check docs.' },
    { step: '04', title: 'Apply or Escalate', desc: 'Proceed to SACLI online admissions or send an office ticket.' },
  ];

  return (
    <div className="relative min-h-screen overflow-hidden">
      {/* Background Video */}
      <video
        autoPlay
        loop
        muted
        playsInline
        className="absolute inset-0 w-full h-full object-cover z-0"
      >
        <source src="/bg-video.mp4" type="video/mp4" />
      </video>

      {/* Dark overlay */}
      <div className="absolute inset-0 bg-gradient-to-b from-black/75 via-black/65 to-slate-950/90 z-10" />

      {/* Content */}
      <div className="relative z-20 flex flex-col min-h-screen">
        {/* Top Navigation Bar */}
        <header className="border-b border-white/10 backdrop-blur-md bg-black/30">
          <div className="max-w-6xl mx-auto px-6 py-3.5 flex items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <img
                src="/40THAnniv_Logo.png"
                alt="SACLI Logo"
                className="w-9 h-9 object-contain"
              />
              <div>
                <span className="text-white font-bold tracking-wide text-base">ADMIT</span>
                <span className="hidden sm:inline text-white/40 text-xs ml-2">
                  St. Anne College Lucena, Inc.
                </span>
              </div>
            </div>

            <div className="flex items-center gap-2.5">
              {isAuthenticated ? (
                <>
                  <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-full bg-white/10 border border-white/15 text-xs text-white/80">
                    <span className="w-2 h-2 rounded-full bg-green-400" />
                    <span className="font-semibold text-white">{user?.username}</span>
                    {user?.education_level && (
                      <span className="text-yellow-300">
                        ({LEVEL_LABELS[user.education_level] || user.education_level})
                      </span>
                    )}
                  </div>
                  <TransitionLink
                    to="/onboarding"
                    className="px-3 py-1.5 rounded-lg text-xs text-white/75 hover:text-white border border-white/15 hover:bg-white/10 transition"
                  >
                    Change Level
                  </TransitionLink>
                  <button
                    onClick={logout}
                    className="px-3 py-1.5 rounded-lg text-xs text-white/70 hover:text-red-300 border border-white/15 hover:border-red-400/40 transition"
                  >
                    Sign Out
                  </button>
                </>
              ) : (
                <>
                  <TransitionLink
                    to="/login"
                    className="px-4 py-1.5 rounded-lg text-xs font-semibold text-white/85 hover:text-white border border-white/20 hover:bg-white/10 transition"
                  >
                    Sign In
                  </TransitionLink>
                  <TransitionLink
                    to="/register"
                    className="px-4 py-1.5 rounded-lg text-xs font-semibold text-slate-900 bg-yellow-400 hover:bg-yellow-300 transition"
                  >
                    Sign Up
                  </TransitionLink>
                </>
              )}
            </div>
          </div>
        </header>

        {/* Hero Section */}
        <section className="flex flex-col items-center justify-center px-6 pt-14 pb-10 max-w-4xl mx-auto w-full text-center">
          <div className="inline-flex items-center gap-2 px-3.5 py-1 rounded-full bg-yellow-500/15 border border-yellow-400/30 text-yellow-300 text-xs font-medium tracking-wide mb-6">
            Grounded AI Admissions Copilot • SACLI
          </div>
          <h1 className="text-5xl sm:text-7xl font-extrabold text-white tracking-tight mb-4 drop-shadow-lg">
            ADMIT
          </h1>
          <p className="text-white/80 text-lg sm:text-xl max-w-2xl mb-8 leading-relaxed">
            Your end-to-end guide to <span className="text-yellow-300 font-semibold">St. Anne College Lucena, Inc.</span> admissions — from personalized requirements and tuition estimates to verified answers.
          </p>

          <div className="flex flex-col sm:flex-row gap-3.5 items-center">
            <TransitionLink
              to="/chat"
              className="px-10 py-4 rounded-2xl font-bold text-base text-slate-950 bg-gradient-to-r from-yellow-400 to-yellow-300 hover:from-yellow-300 hover:to-yellow-200 shadow-2xl transition-all hover:scale-105 active:scale-95"
            >
              {isAuthenticated ? 'Continue to Assistant →' : 'Start Guided Chat →'}
            </TransitionLink>
            <a
              href="https://sacli.edu.ph/admissions/"
              target="_blank"
              rel="noreferrer"
              className="px-8 py-4 rounded-2xl font-semibold text-base text-white backdrop-blur-md bg-white/10 border border-white/25 hover:bg-white/20 transition-all"
            >
              Official Admissions Portal ↗
            </a>
          </div>
        </section>

        {/* 4-Step E2E Admissions Journey */}
        <section className="px-6 py-6">
          <div className="max-w-5xl mx-auto">
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
              {journeySteps.map((item) => (
                <div
                  key={item.step}
                  className="backdrop-blur-md bg-white/5 border border-white/15 rounded-2xl p-4 flex flex-col gap-1.5"
                >
                  <span className="text-xs font-bold text-yellow-400 tracking-widest">
                    STEP {item.step}
                  </span>
                  <h3 className="text-sm font-semibold text-white">{item.title}</h3>
                  <p className="text-xs text-white/60 leading-relaxed">{item.desc}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Deep-Linked Quick Info Cards */}
        <section className="px-6 py-8">
          <div className="max-w-5xl mx-auto">
            <h2 className="text-sm font-bold text-white/70 text-center mb-5 uppercase tracking-widest">
              Start with a Topic
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {quickInfoCards.map((card) => (
                <TransitionLink
                  key={card.title}
                  to={`/chat?topic=${encodeURIComponent(card.topic)}`}
                  className="block backdrop-blur-md bg-white/10 border border-white/20 rounded-2xl p-5 text-left hover:bg-white/20 hover:border-yellow-400/40 transition-all hover:-translate-y-0.5 shadow-lg group"
                >
                  <span className="inline-block text-[11px] font-semibold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-yellow-500/20 text-yellow-300 border border-yellow-400/30 mb-3">
                    {card.badge}
                  </span>
                  <h3 className="text-white font-semibold mb-1.5 group-hover:text-yellow-300 transition-colors">
                    {card.title}
                  </h3>
                  <p className="text-white/60 text-xs leading-relaxed mb-3">{card.desc}</p>
                  <span className="text-xs font-medium text-yellow-300/80 group-hover:text-yellow-300">
                    Ask ADMIT →
                  </span>
                </TransitionLink>
              ))}
            </div>
          </div>
        </section>

        {/* Footer */}
        <footer className="px-6 py-6 mt-auto">
          <div className="max-w-6xl mx-auto border-t border-white/15 pt-5 flex flex-col sm:flex-row items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <img
                src="/40THAnniv_Logo.png"
                alt="SACLI"
                className="w-7 h-7 object-contain"
              />
              <span className="text-white/60 text-xs">
                St. Anne College Lucena, Inc. • Diversion Rd., Brgy. Gulang-Gulang, Lucena City
              </span>
            </div>
            <p className="text-white/40 text-xs">
              &copy; {new Date().getFullYear()} SACLI — ADMIT Admissions Assistant
            </p>
          </div>
        </footer>
      </div>
    </div>
  );
};

export default HomePage;
