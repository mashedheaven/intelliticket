-- Documentation for the SQL script:

-- incidents table:
--   - Stores incident data for the ticket management system.
--   - Columns:
--     - number: Primary key, unique identifier for the incident.
--     - priority: Priority level of the incident.
--     - state: Current state of the incident.
--     - short_description: Brief description of the incident.
--     - task_type: Type of task associated with the incident.
--     - tower: Business tower or domain related to the incident.
--     - description: Detailed description of the incident.
--     - configuration_item: Configuration item associated with the incident.
--     - impact: Impact level of the incident.
--     - root_cause: Root cause of the incident.
--     - urgency: Urgency level of the incident.
--     - severity: Severity level of the incident.
--     - business_impact: Business impact caused by the incident.
--     - resolution_codes: Codes used for resolution.
--     - resolution_notes: Notes related to the resolution.
--     - ci_root_cause: Root cause related to the configuration item.
--     - comments_work_notes: Comments or work notes related to the incident.
--     - reopen_date: Timestamp when the incident was reopened.
--     - created_at: Timestamp when the ticket was submitted.
--     - updated_at: Timestamp of the last update.
--     - resolution_date_time: Timestamp when the ticket was resolved or closed.

-- issue_categorization table:
--   - Stores issue categorization data.
--   - Columns:
--     - issue_category: Primary key, category of the issue.
--     - keywords: Keywords associated with the issue category.
--     - support_group: Support group responsible for the issue category.
--     - clarification_questions: Questions for clarifying the issue.

-- users table:
--   - Stores user information for the ticket management system.
--   - Columns:
--     - id: Auto-incremented primary key.
--     - name: Name of the user.
--     - email: Unique email address of the user.
--     - role: Role of the user (User, Technician, Admin).
--     - team: Assignment group or team of the user.

-- comments table:
--   - Stores work notes, resolution notes, and updates for tickets.
--   - Columns:
--     - id: Auto-incremented primary key.
--     - ticket_id: Foreign key linking to incidents table.
--     - comment: Body of the comment or note.
--     - author: Person who added the comment.
--     - type: Type of comment (Work note, Additional comment).
--     - created_at: Timestamp when the comment was created.

-- knowledge_articles table:
--   - Stores knowledge base articles for search and recommendation.
--   - Columns:
--     - id: Auto-incremented primary key.
--     - title: Title of the knowledge base article.
--     - content: Body of the article.
--     - tags: Array of tags associated with the article.
--     - created_at: Timestamp when the article was created.
--     - updated_at: Timestamp when the article was last updated.
--   - Index:
--     - GIN index on tags column for efficient tag searching.
--   - Trigger:
--     - Automatically updates the updated_at column when the article is modified.


-- This script creates the database and the table for storing incident data which is the Issue History table.
CREATE TABLE incidents (
    number VARCHAR(20) PRIMARY KEY,
    priority VARCHAR(20),
    state VARCHAR(20),
    short_description TEXT,
    task_type VARCHAR(20),
    tower VARCHAR(50),
    description TEXT,
    configuration_item VARCHAR(100),
    impact VARCHAR(100),
    root_cause VARCHAR(100),
    urgency VARCHAR(20),
    severity VARCHAR(20),
    business_impact TEXT,
    resolution_codes VARCHAR(100),
    resolution_notes TEXT,
    ci_root_cause VARCHAR(100),
    comments_work_notes TEXT,
    reopen_date TIMESTAMP
);
-- This script creates the database and the table for storing issue categorization data.
CREATE TABLE issue_categorization (
    issue_category TEXT PRIMARY KEY,
    keywords TEXT,
    support_group TEXT,
    clarification_questions TEXT
);

-- First add the columns
ALTER TABLE public.incidents
ADD COLUMN created_at TIMESTAMP,
ADD COLUMN updated_at TIMESTAMP;

-- Then add comments to the columns
COMMENT ON COLUMN public.incidents.created_at IS 'When ticket was submitted';
COMMENT ON COLUMN public.incidents.updated_at IS 'Last update';

-- This script creates the database and the table for storing issue categorization data.



CREATE TABLE IF NOT EXISTS public.users
(
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    role TEXT NOT NULL CHECK (role IN ('User', 'Technician', 'Admin')),
    team TEXT,
    CONSTRAINT valid_email CHECK (email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')
);

-- Add comments to document the table and columns
COMMENT ON TABLE public.users IS 'Stores user information for the ticket management system';
COMMENT ON COLUMN public.users.id IS 'Auto ID';
COMMENT ON COLUMN public.users.name IS 'Requester''s name';
COMMENT ON COLUMN public.users.email IS 'Email';
COMMENT ON COLUMN public.users.role IS 'User, Technician, Admin';
COMMENT ON COLUMN public.users.team IS 'Assignment group';


CREATE TABLE IF NOT EXISTS public.comments (
    id SERIAL PRIMARY KEY,
    ticket_id VARCHAR(20) NOT NULL,
    comment TEXT NOT NULL,
    author TEXT NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('Work note', 'Additional comment')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_ticket_id FOREIGN KEY (ticket_id) REFERENCES public.incidents("number")
);

-- Add comments to document the table and columns
COMMENT ON TABLE public.comments IS 'Stores work notes, resolution notes, and updates per ticket';
COMMENT ON COLUMN public.comments.id IS 'Auto ID';
COMMENT ON COLUMN public.comments.ticket_id IS 'Link to tickets.id';
COMMENT ON COLUMN public.comments.comment IS 'Note or comment body';
COMMENT ON COLUMN public.comments.author IS 'Person who added it';
COMMENT ON COLUMN public.comments.type IS 'Work note, Additional comment';
COMMENT ON COLUMN public.comments.created_at IS 'Timestamp of comment';



CREATE TABLE IF NOT EXISTS public.knowledge_articles (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    tags TEXT[] DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Add comments to document the table and columns
COMMENT ON TABLE public.knowledge_articles IS 'Knowledge base articles for search/recommendation using Haystack or FAISS';
COMMENT ON COLUMN public.knowledge_articles.id IS 'Primary key identifier';
COMMENT ON COLUMN public.knowledge_articles.title IS 'Title of KB article';
COMMENT ON COLUMN public.knowledge_articles.content IS 'Article body';
COMMENT ON COLUMN public.knowledge_articles.tags IS 'Array of tags, e.g. ["network", "ethernet"]';
COMMENT ON COLUMN public.knowledge_articles.created_at IS 'When the article was created';
COMMENT ON COLUMN public.knowledge_articles.updated_at IS 'When the article was last updated';

-- Create a GIN index for efficient tag searching
CREATE INDEX idx_knowledge_articles_tags ON public.knowledge_articles USING GIN(tags);

-- Create a function to update the updated_at timestamp
CREATE OR REPLACE FUNCTION update_knowledge_articles_modtime()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create a trigger to automatically update the updated_at timestamp
CREATE TRIGGER update_knowledge_articles_modtime
BEFORE UPDATE ON public.knowledge_articles
FOR EACH ROW
EXECUTE FUNCTION update_knowledge_articles_modtime();

ALTER TABLE public.incidents
ADD COLUMN classified_category TEXT;

COMMENT ON COLUMN public.incidents.classified_category IS 'Categorization of the incident, e.g. Access & Connectivity';

CREATE TABLE IF NOT EXISTS public.urgency (
    urgency_level TEXT PRIMARY KEY,
    keywords TEXT NOT NULL
);

COMMENT ON TABLE public.urgency IS 'Maps urgency levels to associated keywords for classification';
COMMENT ON COLUMN public.urgency.urgency_level IS 'Urgency level (Low, Moderate, High, Critical)';
COMMENT ON COLUMN public.urgency.keywords IS 'Semicolon-separated list of keywords indicating urgency';

INSERT INTO public.urgency (urgency_level, keywords) VALUES
('Low', 'not urgent; can wait; whenever; no rush; no hurry; later; not immediate; no immediate impact; not time-sensitive; can be scheduled; low priority; minor issue; minor bug; cosmetic issue; non-critical system; test environment; periodic; occasional'),
('Moderate', 'soon; please check; please look into; within a day; within a few hours; when possible; when free; not immediate; please investigate; would appreciate a look; not critical but important; within the next shift; by end of day; intermittent issue;'),
('High', 'urgent; quickly; need this now; today; hurry; need access now; need server now; need app now; critical for operations; affecting productivity; need resolution soon; high priority; cannot proceed without this; major functionality broken; significant performance impact; affecting multiple users; no workaround; customer impac; service degradation'),
('Critical', 'ASAP; now; immediately; emergency; right away; [X] down now; business-critical; service outage; major incident; complete halt; cannot work without this; total system failure; data loss; security breach; complete outage; cyberattack; breach detected; unauthorized access');


CREATE TABLE IF NOT EXISTS public.impact (
    id SERIAL PRIMARY KEY,
    issue_category TEXT NOT NULL,
    impact_level TEXT NOT NULL,
    keywords TEXT NOT NULL
);

COMMENT ON TABLE public.impact IS 'Maps issue categories and impact levels to associated keywords for classification';
COMMENT ON COLUMN public.impact.id IS 'Auto-incrementing unique identifier';
COMMENT ON COLUMN public.impact.issue_category IS 'Issue category, e.g. Access & Connectivity';
COMMENT ON COLUMN public.impact.impact_level IS 'Impact level, e.g. Low, Medium, High';
COMMENT ON COLUMN public.impact.keywords IS 'Comma-separated list of keywords describing the impact scenario';

CREATE TABLE IF NOT EXISTS public.priority_matrix (
    id SERIAL PRIMARY KEY,
    urgency_level TEXT NOT NULL,
    impact_level TEXT NOT NULL,
    priority_value TEXT NOT NULL,
    UNIQUE(urgency_level, impact_level)
);

COMMENT ON TABLE public.priority_matrix IS 'Maps combinations of urgency and impact to priority levels';
COMMENT ON COLUMN public.priority_matrix.id IS 'Auto-incrementing unique identifier';
COMMENT ON COLUMN public.priority_matrix.urgency_level IS 'Urgency level (Low, Moderate, High, Critical)';
COMMENT ON COLUMN public.priority_matrix.impact_level IS 'Impact level (Low, Medium, High)';
COMMENT ON COLUMN public.priority_matrix.priority_value IS 'Resulting priority value based on matrix';

INSERT INTO public.priority_matrix (urgency_level, impact_level, priority_value) VALUES
('Low', 'Low', '4 - Low'),
('Low', 'Medium', '4 - Low'),
('Low', 'High', '3 - Moderate'),
('Moderate', 'Low', '4 - Low'),
('Moderate', 'Medium', '3 - Moderate'),
('Moderate', 'High', '2 - High'),
('High', 'Low', '3 - Moderate'),
('High', 'Medium', '2 - High'),
('High', 'High', '1 - Critical'),
('Critical', 'Low', '2 - High'),
('Critical', 'Medium', '1 - Critical'),
('Critical', 'High', '1 - Critical');


CREATE TABLE IF NOT EXISTS public.priority_to_agent (
    id SERIAL PRIMARY KEY,
    priority TEXT NOT NULL,
    agent_level TEXT NOT NULL,
    agent_description TEXT NOT NULL
);

COMMENT ON TABLE public.priority_to_agent IS 'Maps ticket priority to agent level and agent description';
COMMENT ON COLUMN public.priority_to_agent.id IS 'Auto-incrementing unique identifier';
COMMENT ON COLUMN public.priority_to_agent.priority IS 'Priority (e.g., 1 - Critical)';
COMMENT ON COLUMN public.priority_to_agent.agent_level IS 'Agent Level (e.g., L1, L2, L3)';
COMMENT ON COLUMN public.priority_to_agent.agent_description IS 'Description of agent expertise and responsibilities';

INSERT INTO public.priority_to_agent (priority, agent_level, agent_description) VALUES
('1 - Critical', 'L3', 'Deep expertise (engineering, development, vendor coordination)'),
('2 - High', 'L2', 'More technical, specialized support (system-level issues, application support)'),
('3 - Moderate', 'L1', 'Frontline support (basic issues, password resets, general troubleshooting)'),
('4 - Low', 'L1', 'Frontline support (basic issues, password resets, general troubleshooting)');



CREATE TABLE IF NOT EXISTS public.agents (
    id SERIAL PRIMARY KEY,
    agent_name TEXT NOT NULL,
    expertise TEXT NOT NULL,
    group_name TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO public.agents (agent_name, expertise, group_name) VALUES
('Agent 1', 'L3', 'IAM'),
('Agent 2', 'L3', 'IAM'),
('Agent 3', 'L3', 'Infra - Printer'),
('Agent 4', 'L3', 'Infra - Network'),
('Agent 5', 'L3', 'L3'),
('Agent 6', 'L2', 'IAM'),
('Agent 7', 'L2', 'Infra - Printer'),
('Agent 8', 'L2', 'L2'),
('Agent 9', 'L2', 'L2'),
('Agent 10', 'L2', 'L2'),
('Agent 11', 'L1', 'IAM'),
('Agent 12', 'L1', 'Infra - Printer'),
('Agent 13', 'L1', 'Infra - Network'),
('Agent 14', 'L1', 'L1'),
('Agent 15', 'L1', 'L1');



CREATE TABLE IF NOT EXISTS public.issue_resolution (
    id SERIAL PRIMARY KEY,
    issue_category TEXT NOT NULL,
    issue_sub_category TEXT NOT NULL,
    possible_fix TEXT NOT NULL,
    CONSTRAINT unique_issue_combination UNIQUE (issue_category, issue_sub_category, possible_fix)
);

CREATE INDEX idx_issue_resolution_category ON public.issue_resolution(issue_category);
CREATE INDEX idx_issue_resolution_category_subcategory ON public.issue_resolution(issue_category, issue_sub_category);

COMMENT ON TABLE public.issue_resolution IS 'Stores possible fixes for various issue categories and subcategories';
COMMENT ON COLUMN public.issue_resolution.id IS 'Auto-incrementing unique identifier';
COMMENT ON COLUMN public.issue_resolution.issue_category IS 'Main issue category (e.g., Access & Connectivity)';
COMMENT ON COLUMN public.issue_resolution.issue_sub_category IS 'Specific issue sub-category (e.g., Configuration Check)';
COMMENT ON COLUMN public.issue_resolution.possible_fix IS 'Step-by-step resolution instructions';



CREATE TABLE IF NOT EXISTS public.employee (
    id SERIAL PRIMARY KEY,
    employee_id VARCHAR(20) UNIQUE NOT NULL,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    phone VARCHAR(20),
    band VARCHAR(10),
    department TEXT,
    designation TEXT,
    manager_email TEXT,
    date_joined DATE,
    status TEXT DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE public.employee IS 'Master table for all employees in the organization';
COMMENT ON COLUMN public.employee.employee_id IS 'Unique organization employee identifier';
COMMENT ON COLUMN public.employee.band IS 'Employee band/grade (e.g., E3, M2)';
COMMENT ON COLUMN public.employee.department IS 'Department or business unit';
COMMENT ON COLUMN public.employee.designation IS 'Job title or designation';
COMMENT ON COLUMN public.employee.manager_email IS 'Manager''s email address';
COMMENT ON COLUMN public.employee.date_joined IS 'Date employee joined the organization';
COMMENT ON COLUMN public.employee.status IS 'Employment status: Active or Inactive';

CREATE OR REPLACE FUNCTION update_employee_modtime()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_employee_modtime
BEFORE UPDATE ON public.employee
FOR EACH ROW
EXECUTE FUNCTION update_employee_modtime();




ALTER TABLE public.incidents
-- Requester details
ADD COLUMN requester_employee_id VARCHAR(20),
ADD COLUMN requester_name TEXT,
ADD COLUMN requester_email TEXT,
ADD COLUMN requester_phone VARCHAR(20),

-- Assigned-to (agent) details
ADD COLUMN assigned_to_employee_id VARCHAR(20),
ADD COLUMN assigned_to_name TEXT,
ADD COLUMN assigned_to_email TEXT;

ALTER TABLE public.incidents
ADD CONSTRAINT fk_requester_employee
    FOREIGN KEY (requester_employee_id) REFERENCES public.employee(employee_id),
ADD CONSTRAINT fk_assigned_to_employee
    FOREIGN KEY (assigned_to_employee_id) REFERENCES public.employee(employee_id);



ALTER TABLE public.incidents
ADD COLUMN classified_sub_category TEXT;

COMMENT ON COLUMN public.incidents.classified_sub_category IS 'Sub-category classification of the incident';

ALTER TABLE public.incidents
ADD COLUMN resolution_date_time TIMESTAMP;

COMMENT ON COLUMN public.incidents.resolution_date_time IS 'When the ticket was resolved or closed';
