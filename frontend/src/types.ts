/** Shared API contracts for the Rules Explorer feature. */
export interface Category {
  id: number;
  name: string;
  icon: string;
  slug: string;
  ruleCount: number;
}

export interface Rule {
  ruleNumber: string;
  title: string;
  description: string;
  mandatory: boolean | null;
  section: string;
  source: string;
  lastUpdated: string | null;
}
