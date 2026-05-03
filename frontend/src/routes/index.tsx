import { LayoutDefault } from "@/layouts";
import { Dashboard } from "@/pages/Dashboard";

const routes = [
  {
    path: "/api/report",
    element: <LayoutDefault />,
    children: [
      {
        path: "",
        element: <Dashboard/>
      }
    ]
  }
]


export default routes;