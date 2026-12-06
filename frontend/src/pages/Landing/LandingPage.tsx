import { PageLoader } from "../../components/animations/PageLoader";
import { EducationSection } from "../../components/landing/EducationSection";
import { FeatureHighlights } from "../../components/landing/FeatureHighlights";
import { FinalCTA } from "../../components/landing/FinalCTA";
import { HeroSection } from "../../components/landing/HeroSection";
import { MarketsSection } from "../../components/landing/MarketsSection";
import { MarketTicker } from "../../components/landing/MarketTicker";
import { PlatformFeatures } from "../../components/landing/PlatformFeatures";
import { TradingPotential } from "../../components/landing/TradingPotential";
import { Footer } from "../../components/layout/Footer";
import { Navbar } from "../../components/layout/Navbar";

export function LandingPage() {
  return (
    <div className="min-h-screen bg-[#050505] text-white antialiased selection:bg-gold/30 selection:text-champagne">
      <PageLoader />
      <Navbar />
      <main>
        <HeroSection />
        <MarketTicker />
        <FeatureHighlights />
        <TradingPotential />
        <MarketsSection />
        <PlatformFeatures />
        <EducationSection />
        <FinalCTA />
      </main>
      <Footer />
    </div>
  );
}
