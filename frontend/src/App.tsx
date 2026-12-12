import {
  BrowserRouter,
  Routes,
  Route,
} from "react-router-dom";

import Sidebar from "./components/layout/Sidebar";
import Header from "./components/layout/Header";

import HomePage from "./pages/HomePage";
import CasesPage from "./pages/CasesPage";
import CaseDetailPage from "./pages/CaseDetailPage";

export default function App() {
  return (
      <BrowserRouter>

        <div className="flex min-h-screen
                            bg-pratica-background">

          <Sidebar />

          <div className="flex flex-col flex-1 min-w-0">

            <Header />

            <Routes>
              <Route path="/" element={<HomePage />} />

              <Route
                  path="/cases"
                  element={<CasesPage />
              }
              />
              <Route
                  path="/cases/:caseId"
                  element={<CaseDetailPage />}
              />
            </Routes>

          </div>

        </div>

      </BrowserRouter>
  );
}