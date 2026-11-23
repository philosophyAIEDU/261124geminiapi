import { BrowserRouter, Link, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import { AppStoreProvider } from "./context/AppStore";
import HomePage from "./pages/HomePage";
import AnalyzePage from "./pages/AnalyzePage";
import ResultsPage from "./pages/ResultsPage";
import LearnPage from "./pages/LearnPage";
import GuidePage from "./pages/GuidePage";
import SettingsPage from "./pages/SettingsPage";

function NotFound() {
  return (
    <div className="mx-auto max-w-xl px-4 py-24 text-center">
      <h1 className="text-2xl font-bold text-navy">페이지를 찾을 수 없습니다.</h1>
      <Link to="/" className="mt-6 inline-block rounded-xl bg-navy px-5 py-3 font-semibold text-white">홈으로</Link>
    </div>
  );
}

export default function App() {
  return (
    <AppStoreProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<HomePage />} />
            <Route path="analyze" element={<AnalyzePage />} />
            <Route path="results" element={<ResultsPage />} />
            <Route path="learn" element={<LearnPage />} />
            <Route path="guide" element={<GuidePage />} />
            <Route path="settings" element={<SettingsPage />} />
            <Route path="*" element={<NotFound />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AppStoreProvider>
  );
}
