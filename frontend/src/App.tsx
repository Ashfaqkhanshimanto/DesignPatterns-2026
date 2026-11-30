import { BrowserRouter, Link, Route, Routes } from "react-router-dom";
import AppLayout from "./components/AppLayout";
import ErrorBoundary from "./components/ui/ErrorBoundary";
import DashboardPage from "./pages/DashboardPage";
import HomePage from "./pages/HomePage";

function NotFoundPage() {
  return (
    <div className="mx-auto max-w-xl rounded-xl border border-slate-200 bg-white p-8 text-center shadow-sm">
      <p className="text-xs font-semibold uppercase tracking-wider text-green-700">
        404
      </p>

      <h1 className="mt-2 text-2xl font-bold text-slate-900">
        Page not found
      </h1>

      <p className="mt-2 text-slate-600">
        That page does not exist in the greenhouse dashboard.
      </p>

      <Link
        to="/dashboard"
        className="mt-6 inline-block rounded-lg bg-green-700 px-4 py-2 text-sm font-medium text-white hover:bg-green-800"
      >
        Go to dashboard
      </Link>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <ErrorBoundary>
        <Routes>
          <Route element={<AppLayout />}>
            <Route path="/" element={<HomePage />} />
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </ErrorBoundary>
    </BrowserRouter>
  );
}
