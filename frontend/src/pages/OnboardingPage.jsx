/**
 * OnboardingPage - Education level selection with illustrated buttons
 */
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { authService } from '../services/authService';

const OnboardingPage = () => {
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const educationLevels = [
    {
      id: 'preschool',
      emoji: '👶',
      title: 'PRESCHOOL',
      subtitle: 'Play · Learn · Grow'
    },
    {
      id: 'elementary',
      emoji: '🧒',
      title: 'ELEMENTARY',
      subtitle: 'Build a Strong Foundation'
    },
    {
      id: 'junior_high',
      emoji: '👦',
      title: 'JUNIOR HIGH SCHOOL',
      subtitle: 'Explore · Discover · Excel'
    },
    {
      id: 'senior_high',
      emoji: '👨‍🎓',
      title: 'SENIOR HIGH SCHOOL',
      subtitle: 'Prepare for Your Future'
    },
    {
      id: 'college',
      emoji: '🎓',
      title: 'COLLEGE',
      subtitle: 'Achieve · Lead · Inspire'
    }
  ];

  const handleSelectLevel = async (level) => {
    setLoading(true);
    try {
      await authService.updateProfile(level);
      navigate('/chat');
    } catch (err) {
      console.error('Failed to update profile:', err);
      alert('Failed to update profile. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleSkip = () => {
    navigate('/chat');
  };

  return (
    <div className="relative min-h-screen overflow-hidden bg-gradient-to-br from-green-900 via-green-700 to-green-500">
      {/* Background image */}
      <div className="absolute inset-0 bg-[url('https://images.unsplash.com/photo-1523050854058-8df90110c9f1?q=80&w=1920')] bg-cover bg-center opacity-20" />
      
      {/* Content */}
      <div className="relative z-10 min-h-screen flex flex-col items-center justify-center px-6 py-10">
        
        {/* Logo Badge */}
        <div className="absolute top-6 right-6 flex flex-col items-end gap-2">
          <div className="bg-white rounded-full px-4 py-2 shadow-lg flex items-center gap-2">
            <img
              src="/40THAnniv_Logo.png"
              alt="SACLI Logo"
              className="w-8 h-8 object-contain"
              onError={(e) => {
                e.target.style.display = 'none';
              }}
            />
          </div>
          <div className="bg-white rounded-full px-4 py-1 shadow-lg">
            <p className="text-xs font-semibold text-green-800">ST. ANNE COLLEGE LUCENA, INC.</p>
          </div>
        </div>

        {/* Main Content */}
        <div className="w-full max-w-2xl">
          <h1 className="text-4xl md:text-5xl font-bold text-center mb-10" style={{ color: '#1a5f1a' }}>
            OUR OFFERINGS
          </h1>

          {/* Education Level Buttons */}
          <div className="space-y-4">
            {educationLevels.map((level) => (
              <button
                key={level.id}
                onClick={() => handleSelectLevel(level.id)}
                disabled={loading}
                className="w-full bg-white border-[3px] rounded-2xl p-4 flex items-center gap-6 hover:scale-[1.02] hover:shadow-xl transition-all disabled:opacity-50 disabled:cursor-not-allowed"
                style={{ borderColor: '#fbbf24' }}
              >
                {/* Emoji */}
                <div className="text-6xl flex-shrink-0">
                  {level.emoji}
                </div>

                {/* Text Content */}
                <div className="flex-1 text-left">
                  <div className="inline-block px-4 py-2 rounded-lg mb-1" style={{ backgroundColor: '#1a5f1a' }}>
                    <h3 className="text-white font-bold text-lg">
                      {level.title}
                    </h3>
                  </div>
                  <p className="text-gray-600 text-sm">
                    {level.subtitle}
                  </p>
                </div>

                {/* Arrow */}
                <div className="text-gray-400 flex-shrink-0">
                  <svg xmlns="http://www.w3.org/2000/svg" className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
                  </svg>
                </div>
              </button>
            ))}
          </div>

          {/* Skip Link */}
          <div className="text-center mt-8">
            <button
              onClick={handleSkip}
              className="text-white/80 hover:text-white text-sm underline transition-colors"
            >
              Skip for now
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default OnboardingPage;
