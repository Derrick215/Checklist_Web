import { Routes, Route, Link, useLocation } from "react-router-dom";
import { Layout, Menu } from "antd";
import { HomeOutlined, EditOutlined } from "@ant-design/icons";
import HomePage from "./pages/HomePage";
import ChecklistPage from "./pages/ChecklistPage";
import AssessPage from "./pages/AssessPage";
import AdminPage from "./pages/AdminPage";

const { Header, Content } = Layout;

function AppLayout() {
  const location = useLocation();
  const selectedKey = location.pathname === "/admin" ? "admin" : "home";

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Header style={{ display: "flex", alignItems: "center" }}>
        <div style={{ color: "#fff", fontSize: 18, fontWeight: 600, marginRight: 40 }}>
          云途半导体 · 应用审查清单
        </div>
        <Menu
          theme="dark"
          mode="horizontal"
          selectedKeys={[selectedKey]}
          items={[
            { key: "home", icon: <HomeOutlined />, label: <Link to="/">首页</Link> },
            { key: "admin", icon: <EditOutlined />, label: <Link to="/admin">管理</Link> },
          ]}
          style={{ flex: 1 }}
        />
      </Header>
      <Content style={{ padding: 24, maxWidth: 1400, margin: "0 auto", width: "100%" }}>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/chip/:id" element={<ChecklistPage />} />
          <Route path="/chip/:id/assess" element={<AssessPage />} />
          <Route path="/admin" element={<AdminPage />} />
        </Routes>
      </Content>
    </Layout>
  );
}

export default function App() {
  return <AppLayout />;
}
