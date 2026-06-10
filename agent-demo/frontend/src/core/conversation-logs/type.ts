export interface ConversationMessage {
  event_type?: string;
  content?: string;
  run_id?: string;
  seq?: number;
  [key: string]: unknown;
}

export interface ConversationAnnotation {
  annotation_id: string;
  thread_id: string;
  run_id: string;
  label: string;
  note: string;
  tags: string[];
  created_at: string;
}

export interface ConversationLogResponse {
  thread_id: string;
  messages: ConversationMessage[];
  annotations: ConversationAnnotation[];
}
