CREATE TABLE categories (
	id SERIAL NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	code VARCHAR(40) NOT NULL, 
	description VARCHAR(255), 
	is_active BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (code)
);

CREATE UNIQUE INDEX ix_categories_name ON categories (name);

CREATE TABLE departments (
	id SERIAL NOT NULL, 
	name VARCHAR(150) NOT NULL, 
	code VARCHAR(40) NOT NULL, 
	ministry_or_org VARCHAR(180), 
	state VARCHAR(80), 
	is_active BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (code)
);

CREATE UNIQUE INDEX ix_departments_name ON departments (name);

CREATE TABLE permissions (
	id SERIAL NOT NULL, 
	code VARCHAR(80) NOT NULL, 
	module VARCHAR(60) NOT NULL, 
	description VARCHAR(255), 
	PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_permissions_code ON permissions (code);

CREATE TABLE roles (
	id SERIAL NOT NULL, 
	name VARCHAR(40) NOT NULL, 
	display_name VARCHAR(80) NOT NULL, 
	description VARCHAR(255), 
	is_system BOOLEAN NOT NULL, 
	PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_roles_name ON roles (name);

CREATE TABLE users (
	id SERIAL NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	email VARCHAR(180) NOT NULL, 
	phone VARCHAR(30), 
	password_hash VARCHAR(256) NOT NULL, 
	role VARCHAR(40) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	email_verified BOOLEAN NOT NULL, 
	session_version INTEGER NOT NULL, 
	last_login_at TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_users_role ON users (role);

CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE TABLE audit_logs (
	id SERIAL NOT NULL, 
	user_id INTEGER, 
	action VARCHAR(100) NOT NULL, 
	entity_type VARCHAR(60) NOT NULL, 
	entity_id INTEGER, 
	details TEXT, 
	ip_address VARCHAR(64), 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_audit_logs_action ON audit_logs (action);

CREATE INDEX ix_audit_logs_created_at ON audit_logs (created_at);

CREATE INDEX ix_audit_logs_user_id ON audit_logs (user_id);

CREATE TABLE companies (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	company_name VARCHAR(200) NOT NULL, 
	registration_id VARCHAR(100) NOT NULL, 
	gstin VARCHAR(40), 
	pan_number VARCHAR(20), 
	contact_email VARCHAR(180) NOT NULL, 
	phone VARCHAR(30), 
	website VARCHAR(200), 
	sector VARCHAR(120), 
	state VARCHAR(80), 
	city VARCHAR(80), 
	location VARCHAR(120), 
	annual_turnover FLOAT, 
	years_experience INTEGER, 
	certifications TEXT, 
	msme_registered BOOLEAN NOT NULL, 
	verification_status VARCHAR(40) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_companies_state ON companies (state);

CREATE INDEX ix_companies_company_name ON companies (company_name);

CREATE TABLE documents (
	id SERIAL NOT NULL, 
	owner_type VARCHAR(50) NOT NULL, 
	owner_id INTEGER NOT NULL, 
	document_category VARCHAR(60) NOT NULL, 
	file_name VARCHAR(255) NOT NULL, 
	storage_key VARCHAR(255) NOT NULL, 
	version INTEGER NOT NULL, 
	mime_type VARCHAR(120), 
	file_size INTEGER, 
	is_public BOOLEAN NOT NULL, 
	expiry_date TIMESTAMP WITH TIME ZONE, 
	extracted_text TEXT, 
	uploaded_by INTEGER NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(uploaded_by) REFERENCES users (id)
);

CREATE INDEX ix_documents_owner_type ON documents (owner_type);

CREATE INDEX ix_documents_expiry_date ON documents (expiry_date);

CREATE INDEX ix_documents_owner_id ON documents (owner_id);

CREATE TABLE otp_verifications (
	id SERIAL NOT NULL, 
	user_id INTEGER, 
	email VARCHAR(180) NOT NULL, 
	purpose VARCHAR(40) NOT NULL, 
	otp_code VARCHAR(12) NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	used_at TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_otp_verifications_email ON otp_verifications (email);

CREATE INDEX ix_otp_verifications_user_id ON otp_verifications (user_id);

CREATE TABLE role_permissions (
	id SERIAL NOT NULL, 
	role_id INTEGER NOT NULL, 
	permission_id INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_role_permission UNIQUE (role_id, permission_id), 
	FOREIGN KEY(role_id) REFERENCES roles (id), 
	FOREIGN KEY(permission_id) REFERENCES permissions (id)
);

CREATE INDEX ix_role_permissions_role_id ON role_permissions (role_id);

CREATE INDEX ix_role_permissions_permission_id ON role_permissions (permission_id);

CREATE TABLE system_settings (
	id SERIAL NOT NULL, 
	category VARCHAR(50) NOT NULL, 
	key VARCHAR(100) NOT NULL, 
	value TEXT, 
	is_secret BOOLEAN NOT NULL, 
	description VARCHAR(255), 
	updated_by INTEGER, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(updated_by) REFERENCES users (id)
);

CREATE UNIQUE INDEX ix_system_settings_key ON system_settings (key);

CREATE INDEX ix_system_settings_category ON system_settings (category);

CREATE TABLE tenders (
	id SERIAL NOT NULL, 
	tender_number VARCHAR(80) NOT NULL, 
	title VARCHAR(255) NOT NULL, 
	department_id INTEGER, 
	department VARCHAR(150) NOT NULL, 
	category_id INTEGER, 
	category VARCHAR(120) NOT NULL, 
	state VARCHAR(80), 
	city VARCHAR(80), 
	location VARCHAR(120) NOT NULL, 
	description TEXT NOT NULL, 
	eligibility_criteria TEXT, 
	min_turnover FLOAT, 
	min_experience_years INTEGER, 
	required_certifications TEXT, 
	estimated_value FLOAT NOT NULL, 
	emd_amount FLOAT NOT NULL, 
	tender_fee FLOAT NOT NULL, 
	publication_date TIMESTAMP WITH TIME ZONE, 
	deadline TIMESTAMP WITH TIME ZONE NOT NULL, 
	status VARCHAR(40) NOT NULL, 
	is_public BOOLEAN NOT NULL, 
	cancellation_reason TEXT, 
	assigned_evaluator_id INTEGER, 
	created_by INTEGER NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(department_id) REFERENCES departments (id), 
	FOREIGN KEY(category_id) REFERENCES categories (id), 
	FOREIGN KEY(assigned_evaluator_id) REFERENCES users (id), 
	FOREIGN KEY(created_by) REFERENCES users (id)
);

CREATE INDEX ix_tenders_department ON tenders (department);

CREATE INDEX ix_tenders_title ON tenders (title);

CREATE INDEX ix_tenders_status ON tenders (status);

CREATE INDEX ix_tenders_state ON tenders (state);

CREATE UNIQUE INDEX ix_tenders_tender_number ON tenders (tender_number);

CREATE INDEX ix_tenders_department_id ON tenders (department_id);

CREATE INDEX ix_tenders_category_id ON tenders (category_id);

CREATE INDEX ix_tenders_city ON tenders (city);

CREATE INDEX ix_tenders_location ON tenders (location);

CREATE INDEX ix_tenders_deadline ON tenders (deadline);

CREATE INDEX ix_tenders_category ON tenders (category);

CREATE TABLE bids (
	id SERIAL NOT NULL, 
	tender_id INTEGER NOT NULL, 
	bidder_id INTEGER NOT NULL, 
	company_id INTEGER, 
	bid_reference VARCHAR(80) NOT NULL, 
	bid_amount FLOAT NOT NULL, 
	technical_proposal TEXT NOT NULL, 
	emd_reference VARCHAR(120), 
	tender_fee_reference VARCHAR(120), 
	compliance_notes TEXT, 
	withdrawal_reason TEXT, 
	withdrawn_at TIMESTAMP WITH TIME ZONE, 
	submitted_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	status VARCHAR(40) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(tender_id) REFERENCES tenders (id), 
	FOREIGN KEY(bidder_id) REFERENCES users (id), 
	FOREIGN KEY(company_id) REFERENCES companies (id), 
	UNIQUE (bid_reference)
);

CREATE INDEX ix_bids_bidder_id ON bids (bidder_id);

CREATE INDEX ix_bids_tender_id ON bids (tender_id);

CREATE INDEX ix_bids_status ON bids (status);

CREATE TABLE complaints (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	tender_id INTEGER, 
	subject VARCHAR(255) NOT NULL, 
	category VARCHAR(80) NOT NULL, 
	description TEXT NOT NULL, 
	status VARCHAR(40) NOT NULL, 
	resolution_notes TEXT, 
	resolved_by INTEGER, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	FOREIGN KEY(tender_id) REFERENCES tenders (id), 
	FOREIGN KEY(resolved_by) REFERENCES users (id)
);

CREATE INDEX ix_complaints_status ON complaints (status);

CREATE INDEX ix_complaints_user_id ON complaints (user_id);

CREATE TABLE corrigendums (
	id SERIAL NOT NULL, 
	tender_id INTEGER NOT NULL, 
	corrigendum_number VARCHAR(80) NOT NULL, 
	publication_date TIMESTAMP WITH TIME ZONE NOT NULL, 
	description TEXT NOT NULL, 
	revised_deadline TIMESTAMP WITH TIME ZONE, 
	revised_estimated_value FLOAT, 
	revised_emd_amount FLOAT, 
	revised_tender_fee FLOAT, 
	revised_fields_json TEXT, 
	attachment_name VARCHAR(255), 
	document_id INTEGER, 
	created_by INTEGER NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(tender_id) REFERENCES tenders (id), 
	FOREIGN KEY(document_id) REFERENCES documents (id), 
	FOREIGN KEY(created_by) REFERENCES users (id)
);

CREATE INDEX ix_corrigendums_tender_id ON corrigendums (tender_id);

CREATE TABLE crm_leads (
	id SERIAL NOT NULL, 
	company_id INTEGER, 
	company_name VARCHAR(200) NOT NULL, 
	contact_person VARCHAR(120) NOT NULL, 
	email VARCHAR(180) NOT NULL, 
	phone VARCHAR(30), 
	state VARCHAR(80), 
	city VARCHAR(80), 
	enquiry_subject VARCHAR(255) NOT NULL, 
	status VARCHAR(40) NOT NULL, 
	assigned_to INTEGER, 
	next_follow_up TIMESTAMP WITH TIME ZONE, 
	notes TEXT, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(company_id) REFERENCES companies (id), 
	FOREIGN KEY(assigned_to) REFERENCES users (id)
);

CREATE INDEX ix_crm_leads_status ON crm_leads (status);

CREATE TABLE document_analyses (
	id SERIAL NOT NULL, 
	document_id INTEGER, 
	tender_id INTEGER, 
	file_name VARCHAR(255) NOT NULL, 
	extracted_text TEXT NOT NULL, 
	summary TEXT NOT NULL, 
	eligibility_conditions TEXT, 
	emd_extracted VARCHAR(120), 
	tender_fee_extracted VARCHAR(120), 
	deadline_extracted VARCHAR(120), 
	required_certificates TEXT, 
	important_clauses TEXT, 
	missing_info TEXT, 
	analyzed_by INTEGER NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(document_id) REFERENCES documents (id), 
	FOREIGN KEY(tender_id) REFERENCES tenders (id), 
	FOREIGN KEY(analyzed_by) REFERENCES users (id)
);

CREATE INDEX ix_document_analyses_tender_id ON document_analyses (tender_id);

CREATE INDEX ix_document_analyses_document_id ON document_analyses (document_id);

CREATE TABLE favourite_tenders (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	tender_id INTEGER NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_user_fav_tender UNIQUE (user_id, tender_id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	FOREIGN KEY(tender_id) REFERENCES tenders (id)
);

CREATE INDEX ix_favourite_tenders_user_id ON favourite_tenders (user_id);

CREATE INDEX ix_favourite_tenders_tender_id ON favourite_tenders (tender_id);

CREATE TABLE notifications (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	tender_id INTEGER, 
	title VARCHAR(180), 
	message TEXT NOT NULL, 
	notification_type VARCHAR(50) NOT NULL, 
	email_sent BOOLEAN NOT NULL, 
	read_at TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	FOREIGN KEY(tender_id) REFERENCES tenders (id)
);

CREATE INDEX ix_notifications_user_id ON notifications (user_id);

CREATE TABLE amendment_history (
	id SERIAL NOT NULL, 
	tender_id INTEGER NOT NULL, 
	corrigendum_id INTEGER, 
	field_name VARCHAR(80) NOT NULL, 
	old_value TEXT, 
	new_value TEXT, 
	changed_by INTEGER NOT NULL, 
	changed_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(tender_id) REFERENCES tenders (id), 
	FOREIGN KEY(corrigendum_id) REFERENCES corrigendums (id), 
	FOREIGN KEY(changed_by) REFERENCES users (id)
);

CREATE INDEX ix_amendment_history_corrigendum_id ON amendment_history (corrigendum_id);

CREATE INDEX ix_amendment_history_tender_id ON amendment_history (tender_id);

CREATE TABLE contracts (
	id SERIAL NOT NULL, 
	tender_id INTEGER NOT NULL, 
	awarded_bid_id INTEGER NOT NULL, 
	contract_reference VARCHAR(100) NOT NULL, 
	start_date TIMESTAMP WITH TIME ZONE, 
	end_date TIMESTAMP WITH TIME ZONE, 
	status VARCHAR(40) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (tender_id), 
	FOREIGN KEY(tender_id) REFERENCES tenders (id), 
	FOREIGN KEY(awarded_bid_id) REFERENCES bids (id), 
	UNIQUE (contract_reference)
);

CREATE TABLE crm_communications (
	id SERIAL NOT NULL, 
	lead_id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	channel VARCHAR(30) NOT NULL, 
	summary TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(lead_id) REFERENCES crm_leads (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_crm_communications_lead_id ON crm_communications (lead_id);

CREATE TABLE emd_payments (
	id SERIAL NOT NULL, 
	tender_id INTEGER NOT NULL, 
	bid_id INTEGER, 
	company_id INTEGER, 
	user_id INTEGER NOT NULL, 
	payment_type VARCHAR(30) NOT NULL, 
	amount FLOAT NOT NULL, 
	payment_mode VARCHAR(50) NOT NULL, 
	gateway_provider VARCHAR(40), 
	payment_reference VARCHAR(120) NOT NULL, 
	status VARCHAR(40) NOT NULL, 
	refund_reference VARCHAR(120), 
	refunded_at TIMESTAMP WITH TIME ZONE, 
	remarks TEXT, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(tender_id) REFERENCES tenders (id), 
	FOREIGN KEY(bid_id) REFERENCES bids (id), 
	FOREIGN KEY(company_id) REFERENCES companies (id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	UNIQUE (payment_reference)
);

CREATE INDEX ix_emd_payments_bid_id ON emd_payments (bid_id);

CREATE INDEX ix_emd_payments_tender_id ON emd_payments (tender_id);

CREATE INDEX ix_emd_payments_status ON emd_payments (status);

CREATE INDEX ix_emd_payments_user_id ON emd_payments (user_id);

CREATE TABLE evaluations (
	id SERIAL NOT NULL, 
	bid_id INTEGER NOT NULL, 
	evaluator_id INTEGER NOT NULL, 
	evaluation_type VARCHAR(30) NOT NULL, 
	eligibility_verified BOOLEAN NOT NULL, 
	documents_verified BOOLEAN NOT NULL, 
	score FLOAT NOT NULL, 
	rank_order INTEGER, 
	remarks TEXT NOT NULL, 
	recommendation VARCHAR(50) NOT NULL, 
	approval_status VARCHAR(40) NOT NULL, 
	approved_by INTEGER, 
	approved_at TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(bid_id) REFERENCES bids (id), 
	FOREIGN KEY(evaluator_id) REFERENCES users (id), 
	FOREIGN KEY(approved_by) REFERENCES users (id)
);

CREATE INDEX ix_evaluations_bid_id ON evaluations (bid_id);

CREATE TABLE transactions (
	id SERIAL NOT NULL, 
	emd_payment_id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	transaction_ref VARCHAR(120) NOT NULL, 
	amount FLOAT NOT NULL, 
	currency VARCHAR(10) NOT NULL, 
	tx_type VARCHAR(30) NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	gateway_payload TEXT, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(emd_payment_id) REFERENCES emd_payments (id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	UNIQUE (transaction_ref)
);

CREATE INDEX ix_transactions_emd_payment_id ON transactions (emd_payment_id);
