/**
 * HomePage - Primary landing page for ADMIT
 */
import TransitionLink from '../components/TransitionLink';
import { useAuth } from '../context/AuthContext';

const HomePage = () => {
  const { user, logout, isAuthenticated } = useAuth();

  const quickInfoCards = [
    {
      icon: '📋',
      title: 'Admission Requirements',
      desc: 'Learn what documents and qualifications you need to enroll at SACLI.',
    },
    {
      icon: '📝',
      title: 'Enrollment Steps',
      desc: 'Step-by-step guide through the SACLI enrollment process.',
    },
    {
      icon: '🎓',
      title: 'Scholarships',
      desc: 'Discover available scholarship programs and financial assistance options.',
    },
    {
      icon: '📞',
      title: 'Contact & Support',
      desc: 'Get in touch with the SACLI admissions office for personalized help.',
    },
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
      <div className="absolute inset-0 bg-black/65 z-10" />

      {/* Content */}
      <div className="relative z-20 flex flex-col min-h-screen">

        {/* Hero Section */}
        <section className="flex flex-col items-center justify-center flex-1 px-6 py-16 max-w-4xl mx-auto w-full text-center">
          <img
            src="/40THAnniv_Logo.png"
            alt="SACLI Logo"
            className="w-32 h-32 object-contain drop-shadow-xl mb-6"
          />
          <h1 className="text-7xl font-extrabold text-white tracking-tight mb-4 drop-shadow-lg">
            ADMIT
          </h1>
          <p className="text-yellow-300 text-sm tracking-widest uppercase mb-6">
            SACLI Admissions Assistant
          </p>
          <p className="text-white/80 text-xl max-w-2xl mb-10 leading-relaxed">
            Your AI-powered guide to SACLI admissions, enrollment, scholarships,
            and everything you need to start your journey.
          </p>
          
          <div className="flex flex-col sm:flex-row gap-4">
            <TransitionLink
              to="/chat"
              className="inline-block px-12 py-5 rounded-2xl font-bold text-lg text-white bg-gradient-to-r from-yellow-500 to-yellow-400 hover:from-yellow-400 hover:to-yellow-300 shadow-2xl transition-all hover:scale-105 active:scale-95"
            >
              Start Chatting
            </TransitionLink>
            
            {!isAuthenticated && (
              <TransitionLink
                to="/register"
                className="inline-block px-12 py-5 rounded-2xl font-bold text-lg text-white backdrop-blur-md bg-white/10 border border-white/30 hover:bg-white/20 shadow-xl transition-all hover:scale-105 active:scale-95"
              >
                Sign Up
              </TransitionLink>
            )}
            
            {isAuthenticated && (
              <div className="flex items-center gap-3 px-6 py-3 rounded-2xl backdrop-blur-md bg-white/10 border border-white/20">
                <span className="text-white/80 text-sm">Signed in as</span>
                <span className="text-yellow-300 font-semibold">{user.username}</span>
              </div>
            )}
          </div>
        </section>

        {/* About Section */}
        <section className="px-6 py-12">
          <div className="max-w-3xl mx-auto">
            <div className="backdrop-blur-md bg-white/10 border border-white/20 rounded-2xl p-8 shadow-xl text-center">
              <h2 className="text-2xl font-bold text-white mb-4">What is ADMIT?</h2>
              <p className="text-white/80 leading-relaxed">
                ADMIT is an AI-powered admissions assistant built for{' '}
                <span className="text-yellow-300 font-semibold">
                  St. Anne College Lucena, Inc. (SACLI)
                </span>. Ask about admission requirements, enrollment procedures,
                programs offered, tuition fees, scholarships, and more — and get
                instant, accurate answers anytime.
              </p>
            </div>
          </div>
        </section>

        {/* Quick Info Cards */}
        <section className="px-6 py-8">
          <div className="max-w-5xl mx-auto">
            <h2 className="text-xl font-bold text-white/80 text-center mb-6 uppercase tracking-widest">
              What can I help you with?
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {quickInfoCards.map((card) => (
                <TransitionLink
                  key={card.title}
                  to="/chat"
                  className="block backdrop-blur-md bg-white/10 border border-white/20 rounded-2xl p-6 text-left hover:bg-white/20 transition-all hover:scale-105 active:scale-95 shadow-lg group"
                >
                  <div className="text-3xl mb-3">{card.icon}</div>
                  <h3 className="text-white font-semibold mb-2 group-hover:text-yellow-300 transition-colors">
                    {card.title}
                  </h3>
                  <p className="text-white/60 text-sm leading-relaxed">{card.desc}</p>
                </TransitionLink>
              ))}
            </div>
          </div>
        </section>

        {/* Footer */}
        <footer className="px-6 py-8 mt-auto">
          <div className="max-w-5xl mx-auto border-t border-white/20 pt-6 flex flex-col sm:flex-row items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <img
                src="/40THAnniv_Logo.png"
                alt="SACLI"
                className="w-8 h-8 object-contain"
              />
              <span className="text-white/60 text-sm">
                St. Anne College Lucena, Inc.
              </span>
            </div>
            <p className="text-white/40 text-sm">
              &copy; {new Date().getFullYear()} SACLI — ADMIT Admissions Assistant
            </p>
          </div>
        </footer>
      </div>
    </div>
  );
};

export default HomePage;
