export const PROJECT_STATUSES = ['planned', 'active', 'paused', 'completed'] as const;
export type ProjectStatus = (typeof PROJECT_STATUSES)[number];

export const TASK_STATUSES = ['todo', 'in_progress', 'done'] as const;
export type TaskStatus = (typeof TASK_STATUSES)[number];

export const TASK_PRIORITIES = ['low', 'medium', 'high'] as const;
export type TaskPriority = (typeof TASK_PRIORITIES)[number];

export type TaskDueFilter = 'today' | 'overdue';

export interface Project {
  id: number;
  name: string;
  description: string | null;
  status: ProjectStatus;
  deadline: string | null;
  archived_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface ProjectCreate {
  name: string;
  description?: string | null;
  status?: ProjectStatus;
  deadline?: string | null;
}

export interface ProjectUpdate {
  name?: string;
  description?: string | null;
  status?: ProjectStatus;
  deadline?: string | null;
}

export interface Task {
  id: number;
  title: string;
  description: string | null;
  status: TaskStatus;
  priority: TaskPriority;
  due_date: string | null;
  completed_at: string | null;
  project_id: number | null;
  created_at: string;
  updated_at: string;
}

export interface TaskCreate {
  title: string;
  description?: string | null;
  status?: TaskStatus;
  priority?: TaskPriority;
  due_date?: string | null;
  project_id?: number | null;
}

export interface TaskUpdate {
  title?: string;
  description?: string | null;
  status?: TaskStatus;
  priority?: TaskPriority;
  due_date?: string | null;
  project_id?: number | null;
}

export interface LearningSession {
  id: number;
  topic: string;
  duration_minutes: number;
  notes: string | null;
  session_date: string;
  project_id: number | null;
  created_at: string;
  updated_at: string;
}

export interface LearningSessionCreate {
  topic: string;
  duration_minutes: number;
  notes?: string | null;
  session_date?: string | null;
  project_id?: number | null;
}

export interface LearningSessionUpdate {
  topic?: string;
  duration_minutes?: number;
  notes?: string | null;
  session_date?: string;
  project_id?: number | null;
}

export interface LearningSummary {
  total_sessions: number;
  total_minutes: number;
  total_hours: number;
}

export interface DashboardSummary {
  local_date: string;
  tz: string;
  todays_tasks: Task[];
  overdue_tasks: Task[];
  completed_today_tasks: Task[];
  completed_today_count: number;
  total_completed_count: number;
  active_projects: Project[];
  active_projects_count: number;
  total_learning_minutes: number;
  total_learning_hours: number;
  today_learning_minutes: number;
}
