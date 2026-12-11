import { DataSyncProvider } from './context/DataSyncContext';
import { ProjectsProvider } from './context/ProjectsContext';
import { DashboardPage } from './features/dashboard/DashboardPage';
import { LearningPage } from './features/learning/LearningPage';
import { ProjectsPage } from './features/projects/ProjectsPage';
import { TasksPage } from './features/tasks/TasksPage';
import { useHashRoute, type AppRoute } from './utils/hashRoute';

const NAV_ITEMS: ReadonlyArray<{ route: AppRoute; label: string }> = [
  { route: 'dashboard', label: 'Dashboard' },
  { route: 'tasks', label: 'Tasks' },
  { route: 'projects', label: 'Projects' },
  { route: 'learning', label: 'Learning' },
];

export function App() {
  const { route, navigate } = useHashRoute();

  return (
    <DataSyncProvider>
      <ProjectsProvider>
        <div className="min-h-screen bg-slate-50">
          <header className="border-b border-slate-200 bg-white">
            <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
              <a
                href="#/dashboard"
                className="text-base font-bold tracking-tight text-slate-900"
              >
                LifeOS
              </a>
              <nav aria-label="Primary" className="flex items-center gap-1">
                {NAV_ITEMS.map((item) => {
                  const isActive = route === item.route;
                  return (
                    <a
                      key={item.route}
                      href={`#/${item.route}`}
                      onClick={(e) => {
                        e.preventDefault();
                        navigate(item.route);
                      }}
                      aria-current={isActive ? 'page' : undefined}
                      className={`rounded-lg px-3 py-1.5 text-sm font-medium transition-colors ${
                        isActive
                          ? 'bg-slate-900 text-white'
                          : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                      }`}
                    >
                      {item.label}
                    </a>
                  );
                })}
              </nav>
            </div>
          </header>

          <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6">
            {route === 'dashboard' ? <DashboardPage onNavigate={navigate} /> : null}
            {route === 'tasks' ? <TasksPage /> : null}
            {route === 'projects' ? <ProjectsPage /> : null}
            {route === 'learning' ? <LearningPage /> : null}
          </main>
        </div>
      </ProjectsProvider>
    </DataSyncProvider>
  );
}

export default App;
