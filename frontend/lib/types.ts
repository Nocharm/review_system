export type Role = "drafter" | "reviewer" | "approver";
export type Stage = "draft" | "review" | "approved";
export type DocStatus = "normal" | "rejected";
export type ResolveStatus = "open" | "resolved";
export type ChatRole = "user" | "assistant";
export type SuggestionStatus = "pending" | "accepted" | "rejected" | "stale";
export type WorkflowEventType = "submit" | "approve" | "reject";
export type Section =
  | "purpose"
  | "reason"
  | "details"
  | "budget"
  | "expected_effect"
  | "attachment";

export interface HeaderField {
  id: number;
  key: string;
  label: string;
  value: string;
  order: number;
}

export interface Block {
  id: number;
  section: Section;
  html: string;
  order: number;
}

export interface DocumentRead {
  id: number;
  stage: Stage;
  status: DocStatus;
  reject_reason: string | null;
  fields: HeaderField[];
  blocks: Block[];
}

export interface CommentRead {
  id: number;
  block_id: number;
  anchor_id: number;
  author_role: Role;
  body: string;
  status: ResolveStatus;
  created_at: string;
  resolved_at: string | null;
}

export interface TaskRead {
  id: number;
  comment_id: number | null;
  block_id: number;
  title: string;
  status: ResolveStatus;
  created_at: string;
  resolved_at: string | null;
  resolved_by: Role | null;
}

export interface ChatMessageRead {
  id: number;
  role: ChatRole;
  content: string;
  created_at: string;
}

export interface SuggestionRead {
  id: number;
  task_id: number;
  block_id: number;
  before_html: string;
  after_html: string;
  diff_html: string;
  status: SuggestionStatus;
  created_at: string;
  updated_at: string;
}

export interface WorkflowEventRead {
  id: number;
  event_type: WorkflowEventType;
  actor_role: Role;
  from_stage: Stage;
  to_stage: Stage;
  reason: string | null;
  created_at: string;
}
