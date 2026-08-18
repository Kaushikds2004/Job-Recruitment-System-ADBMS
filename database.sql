CREATE DATABASE IF NOT EXISTS job_management;
USE job_management;

CREATE TABLE IF NOT EXISTS company (
    Company_ID INT NOT NULL,
    Company_Name VARCHAR(100) NOT NULL,
    Location VARCHAR(100) DEFAULT NULL,
    Email VARCHAR(100) DEFAULT NULL,
    Phone VARCHAR(15) NOT NULL,
    PRIMARY KEY (Company_ID),
    UNIQUE KEY uq_company_email (Email)
);

CREATE TABLE IF NOT EXISTS job (
    Job_ID INT NOT NULL,
    Company_ID INT NOT NULL,
    Job_Title VARCHAR(100) NOT NULL,
    Job_Type VARCHAR(50) DEFAULT NULL,
    Salary DECIMAL(10,2) NOT NULL,
    Posted_Date DATE NOT NULL,
    PRIMARY KEY (Job_ID),
    KEY Company_ID (Company_ID),
    CONSTRAINT job_fk_company FOREIGN KEY (Company_ID) REFERENCES company(Company_ID),
    CONSTRAINT chk_job_salary CHECK (Salary >= 0)
);

CREATE TABLE IF NOT EXISTS applicant (
    Applicant_ID INT NOT NULL,
    Applicant_Name VARCHAR(100) NOT NULL,
    Email VARCHAR(100) DEFAULT NULL,
    Phone VARCHAR(15) NOT NULL,
    Qualification VARCHAR(100) DEFAULT NULL,
    Skills VARCHAR(255) DEFAULT NULL,
    PRIMARY KEY (Applicant_ID),
    UNIQUE KEY uq_applicant_email (Email)
);

CREATE TABLE IF NOT EXISTS application (
    Application_ID INT NOT NULL,
    Job_ID INT NOT NULL,
    Applicant_ID INT NOT NULL,
    Apply_Date DATE NOT NULL,
    Status VARCHAR(30) NOT NULL DEFAULT 'Applied',
    PRIMARY KEY (Application_ID),
    UNIQUE KEY uq_job_applicant (Job_ID, Applicant_ID),
    KEY Applicant_ID (Applicant_ID),
    CONSTRAINT application_fk_job FOREIGN KEY (Job_ID) REFERENCES job(Job_ID),
    CONSTRAINT application_fk_applicant FOREIGN KEY (Applicant_ID) REFERENCES applicant(Applicant_ID),
    CONSTRAINT chk_application_status CHECK (Status IN ('Applied','Shortlisted','Selected','Rejected'))
);

CREATE TABLE IF NOT EXISTS interview (
    Interview_ID INT NOT NULL,
    Application_ID INT NOT NULL,
    Interview_Date DATE NOT NULL,
    Interview_Time TIME NOT NULL,
    Result VARCHAR(30) NOT NULL DEFAULT 'Pending',
    PRIMARY KEY (Interview_ID),
    KEY Application_ID (Application_ID),
    CONSTRAINT interview_fk_application FOREIGN KEY (Application_ID) REFERENCES application(Application_ID),
    CONSTRAINT chk_interview_result CHECK (Result IN ('Pending','Passed','Failed'))
);
