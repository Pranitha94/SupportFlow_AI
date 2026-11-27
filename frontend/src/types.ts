export type Role='customer'|'agent'|'admin';
export interface User {id:number;name:string;email:string;role:Role}
export type Category='billing'|'technical'|'account'|'general';
export type Priority='low'|'medium'|'high'|'urgent';
export type Status='open'|'in_progress'|'pending'|'resolved'|'closed';
export interface Message {id:number;body:string;internal:boolean;author_id:number;created_at:string}
export interface Audit {id:number;ticket_id:number|null;actor_id:number;action:string;created_at:string}
export interface Ticket {id:number;title:string;description:string;category:Category;priority:Priority;status:Status;customer_id:number;assignee_id:number|null;version:number;created_at:string;updated_at:string;sla_due_at:string;first_response_at:string|null;resolved_at:string|null;messages?:Message[];audits?:Audit[]}
export interface Page<T> {items:T[];total:number;page:number;page_size:number}
export interface Article {id:number;title:string;content:string;category:Category}
export interface Prediction {category:Category;confidence:number;needs_review:boolean}
export interface Draft {id:number;body:string;provider:string;simulated:boolean;article_ids:number[];source_snapshot:Article[];approved:boolean;warning:string}
export interface Analytics {total:number;open:number;pending:number;resolved:number;avg_response_hours:number|null;avg_resolution_hours:number|null;sla_compliance:number|null;category_distribution:{name:string;value:number}[];agent_workloads:{name:string;value:number}[];trends:{date:string;created:number;resolved:number}[]}
export interface Metrics {accuracy:number;macro_f1:number;train_size:number;test_size:number;status:string;provider:string;evaluation:string;confusion_matrix:number[][];labels:string[]}
