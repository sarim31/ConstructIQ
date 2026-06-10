export interface Project {
  id: number;
  name: string;
  created_at: string;
}

export interface Drawing {
  id: number;
  project_id: number;
  filename: string;
  page_count: number;
  uploaded_at: string;
}

export interface Sheet {
  id: number;
  drawing_id: number;
  page_number: number;
  sheet_number: string | null;
  title: string | null;
  discipline: string | null;
  revision: string | null;
}

export interface SearchHit {
  sheet: Sheet;
  snippet: string;
}

export interface AskResponse {
  answer: string;
  provider: string;
  sources: Sheet[];
}
