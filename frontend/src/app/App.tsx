import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Navigate, Outlet, Route, Routes } from "react-router-dom";
import { Spinner } from "../components/ui";
import { AdminPage } from "../features/admin/AdminPage";
import { AuthProvider, useAuth } from "../features/auth/AuthContext";
import { LoginPage, RegisterPage } from "../features/auth/AuthPages";
import { ChatPage } from "../features/chat/ChatPage";

const client = new QueryClient({ defaultOptions: { queries: { refetchOnWindowFocus: false, retry: 1 } } });

function Protected({ admin = false }: { admin?: boolean }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-8"><Spinner /></div>;
  if (!user) return <Navigate to="/login" replace />;
  if (admin && user.role !== "admin") return <Navigate to="/" replace />;
  return <Outlet />;
}

export default function App() {
  return (
    <QueryClientProvider client={client}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route element={<Protected />}><Route path="/" element={<ChatPage />} /><Route path="/c/:id" element={<ChatPage />} /></Route>
            <Route element={<Protected admin />}><Route path="/admin" element={<AdminPage />} /></Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}
