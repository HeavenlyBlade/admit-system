/**
 * OnboardingPage - Modern frosted-glass education level selector
 * Matches ADMIT's dark SACLI theme and tailors chat + tools to the user's level.
 */
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const OnboardingPage = () => {
  const [loadingLevel, setLoadingLevel] = useState(null);
  const [error, setError] = useState('');
  const navigate = useNavigate();
  const { user, updateProfile } = useAuth();

  const educationLevels = [
    {
      id: 'preschool',
      dept: 'IBED',
      title: 'Preschool',
      subtitle: 'Nursery & Kindergarten • Early Childhood Foundation',
    },
    {
      id: 'elementary',
      dept: 'IBED',
      title: 'Elementary',
      subtitle: 'Grades 1 to 6 • Basic Education',
    },
    {
      id: 'junior_high',
      dept: 'IBED',
      title: 'Junior High School',
      subtitle: 'Grades 7 to 10 • Secondary Foundation',
    },
    {
      id: 'senior_high',
      dept: 'SHS',
      title: 'Senior High School',
      subtitle: 'Grades 11 to 12 • STEM, ABM, HUMSS & TVL Tracks',
    },
    {
      id: 'college',
      dept: 'HED',
      title: 'College / Higher Education',
      subtitle: 'Undergraduate Degrees • Nursing, Dentistry, IT, Business & More',
    },
  ];

  const handleSelectLevel = async (levelId) => {
    setError('');
    setLoadingLevel(levelId);
    try {
      await updateProfile(levelId);
      sessionStorage.removeItem('admit_onboarding_skipped');
      navigate('/chat');
    } catch (err) {
      console.error('Failed to update profile:', err);
      setError(err.message || 'Failed to update profile. Please try again.');
    } finally {
      setLoadingLevel(null);
    }
  };

  const handleSkip = () => {
    sessionStorage.setItem('admit_onboarding_skipped', '1');
    navigate('/chat');
  };

  return (
    <div className="relative min-h-screen overflow-hidden bg-slate-950">
      {/* Background Video (desktop) + gradient fallback (mobile) */}
      <video
        autoPlay
        loop
        muted
        playsInline
        preload="none"
        className="absolute inset-0 w-full h-full object-cover z-0 hidden md:block"
      >
        <source src="/bg-video.mp4" type="video/mp4" />
      </video>
      <div className="absolute inset-0 bg-gradient-to-br from-slate-950 via-green-950 to-slate-900 md:bg-black/70 z-10" />

      {/* Content */}
      <div className="relative z-20 min-h-screen flex flex-col items-center justify-center px-6 py-10">
        {/* Brand Header */}
        <div className="flex flex-col items-center text-center mb-8">
          <img
            src="/40THAnniv_Logo.png"
            alt="SACLI Logo"
            className="w-16 h-16 object-contain drop-shadow-xl mb-3"
          />
          <span className="inline-block px-3 py-1 rounded-full bg-yellow-500/15 border border-yellow-400/30 text-yellow-300 text-xs font-semibold tracking-wider uppercase mb-3">
            Step 1 of 2 • Personalize Your Experience
          </span>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight mb-2">
            What level are you inquiring for?
          </h1>
          <p className="text-white/70 text-sm max-w-lg">
            ADMIT will tailor admission requirements, enrollment checklists, and tuition estimates to your selected SACLI department.
          </p>
        </div>

        {/* Inline Error Banner */}
        {error && (
          <div className="w-full max-w-2xl mb-4 px-4 py-3 rounded-xl bg-red-500/20 border border-red-400/40 text-red-200 text-sm text-center">
            {error}
          </div>
        )}

        {/* Education Level Cards */}
        <div className="w-full max-w-2xl space-y-3">
          {educationLevels.map((level) => {
            const isCurrent = user?.education_level === level.id;
            const isBusy = loadingLevel === level.id;
            return (
              <button
                key={level.id}
                type="button"
                onClick={() => handleSelectLevel(level.id)}
                disabled={loadingLevel !== null}
                className={`w-full text-left backdrop-blur-md rounded-2xl p-4 sm:p-5 flex items-center justify-between gap-4 border transition-all disabled:opacity-50 disabled:cursor-not-allowed group ${
                  isCurrent
                    ? 'bg-yellow-500/20 border-yellow-400 shadow-lg'
                    : 'bg-white/10 border-white/15 hover:bg-white/20 hover:border-yellow-400/50 hover:-translate-y-0.5'
                }`}
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2.5 mb-1">
                    <span className="px-2 py-0.5 rounded-md text-[11px] font-bold tracking-wider bg-yellow-400/20 text-yellow-300 border border-yellow-400/30">
                      {level.dept}
                    </span>
                    <h3 className="text-white font-bold text-base sm:text-lg group-hover:text-yellow-300 transition-colors">
                      {level.title}
                    </h3>
                    {isCurrent && (
                      <span className="text-[11px] text-green-300 font-semibold">
                        Current
                      </span>
                    )}
                  </div>
                  <p className="text-white/65 text-xs sm:text-sm">
                    {level.subtitle}
                  </p>
                </div>

                <div className="text-white/40 group-hover:text-yellow-300 transition-colors flex-shrink-0">
                  {isBusy ? (
                    <span className="text-xs text-yellow-300 font-semibold">Saving...</span>
                  ) : (
                    <svg xmlns="http://www.w3.org/2000/svg" className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
                    </svg>
                  )}
                </div>
              </button>
            );
          })}
        </div>

        {/* Skip Action */}
        <div className="mt-7 flex items-center gap-4">
          <button
            type="button"
            onClick={handleSkip}
            disabled={loadingLevel !== null}
            className="px-5 py-2 rounded-xl text-sm text-white/75 hover:text-white border border-white/15 hover:bg-white/10 transition-colors"
          >
            Skip for now →
          </button>
        </div>
      </div>
    </div>
  );
};

export default OnboardingPage;
