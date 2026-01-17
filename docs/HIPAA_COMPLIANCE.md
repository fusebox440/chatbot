# HIPAA COMPLIANCE & SECURITY DOCUMENTATION

**Medical RAG Chatbot - Healthcare Data Protection**

---

## TABLE OF CONTENTS

1. [HIPAA Overview](#hipaa-overview)
2. [Security Controls](#security-controls)
3. [Encryption](#encryption)
4. [Access Control](#access-control)
5. [Audit & Accountability](#audit--accountability)
6. [Data Breach Response](#data-breach-response)

---

## HIPAA OVERVIEW

### What is HIPAA?

**Health Insurance Portability and Accountability Act** - Federal law protecting patient health information (PHI).

### Our HIPAA Status

**Business Associate Agreement (BAA)**
- ✅ Signed BAA with Anthropic (Claude API)
- ✅ Signed BAA with OpenAI (embeddings)
- ✅ Pinecone BAA for vector storage
- ✅ PostgreSQL compliance certification

### Key Requirements

- **Administrative Safeguards**: Policies, training, access controls
- **Physical Safeguards**: Data center security, device protection
- **Technical Safeguards**: Encryption, access logs, integrity controls
- **Organizational Requirements**: Breach notification, documentation

---

## SECURITY CONTROLS

### User Authentication (Administrative)

```
REQUIREMENT: Unique user identification
IMPLEMENTATION:

1. Email-based authentication
   ├─ Email: clinician@hospital.com
   ├─ Unique identifier: user_123 (UUID)
   └─ Immutable account record

2. Multi-Factor Authentication (MFA)
   ├─ First factor: Password (bcrypt hashed)
   ├─ Second factor: TOTP (Time-based One-Time Password)
   │   └─ App: Google Authenticator, Authy, Microsoft Authenticator
   ├─ Emergency backup codes
   └─ Recovery process for lost MFA device

3. Session Management
   ├─ JWT tokens: 24-hour expiration
   ├─ Refresh tokens: 7-day expiration
   ├─ Redis session store: Tracks active sessions
   └─ Logout: Invalidates all tokens immediately

COMPLIANCE:
✓ Unique user identification
✓ Authentication (password + MFA)
✓ Session management
✓ Audit of authentication events
```

### Access Control (Administrative)

```
REQUIREMENT: Limited access to authorized users only
IMPLEMENTATION:

1. Role-Based Access Control (RBAC)
   
   Role: clinician
   └─ Permissions:
      ├─ query: Can submit questions to RAG
      ├─ documents_view: Can see uploaded documents
      ├─ documents_upload: Can upload medical documents
      ├─ audit_view_own: Can view own query audit logs
      └─ profile_edit: Can edit own profile
   
   Role: researcher
   └─ Permissions: (all clinician + )
      ├─ documents_view_all: Can access all documents
      ├─ audit_view_all: Can view all audit logs
      └─ analytics_view: Can view usage analytics
   
   Role: admin
   └─ Permissions:
      ├─ * (all permissions)
      ├─ user_management: Create/modify/delete users
      ├─ system_config: Configure system settings
      └─ compliance_report: Generate compliance reports

2. Document-Level Access Control
   
   Document Attributes:
   ├─ owner_id: User who uploaded
   ├─ access_level: "private" | "team" | "public"
   ├─ allowed_users: [user_123, user_456]
   └─ allowed_departments: ["cardiology", "pediatrics"]
   
   Query Filter:
   SELECT documents WHERE (
       access_level = "public"
       OR owner_id = current_user
       OR current_user IN allowed_users
       OR current_user.department IN allowed_departments
       AND current_user.role >= REQUIRED_ROLE
   )

3. API Endpoint Protection
   
   @app.get("/api/documents/{doc_id}")
   @require_auth(role="clinician")
   @check_document_access(doc_id)
   def get_document(doc_id: str):
       # Only accessible if user has permissions
       pass

COMPLIANCE:
✓ User identification & authentication
✓ Access limited to authorized personnel
✓ Role-based permissions
✓ Audit of access attempts
```

### Encryption (Technical)

```
REQUIREMENT: Protect data in transit and at rest
IMPLEMENTATION:

1. IN TRANSIT (Data moving between systems)
   
   TLS 1.3 Protocol:
   ├─ Browser → Backend: HTTPS with TLS 1.3
   ├─ Backend → OpenAI: HTTPS with TLS 1.3
   ├─ Backend → Anthropic: HTTPS with TLS 1.3
   ├─ Backend → Pinecone: HTTPS with TLS 1.3
   └─ Backend → PostgreSQL: SSL connection
   
   Certificate Management:
   ├─ Certificate Authority: AWS Certificate Manager
   ├─ Auto-renewal: 30 days before expiry
   ├─ Domain validation: Email verification
   └─ Key size: 2048-bit RSA (or equivalent)
   
   Configuration:
   ```
   # FastAPI middleware
   @app.middleware("http")
   async def https_redirect(request, call_next):
       if request.url.scheme != "https" and ENV == "production":
           return RedirectResponse(url=request.url.replace("http", "https"))
       return await call_next(request)
   ```

2. AT REST (Data stored in databases)
   
   PostgreSQL Encryption:
   ├─ Transparent Data Encryption (TDE): pgcrypto extension
   ├─ Encryption key: Stored in AWS Secrets Manager
   ├─ Algorithm: AES-256-GCM
   ├─ Tables encrypted: audit_logs, sessions, sensitive_metadata
   └─ Automatic key rotation: Quarterly
   
   Encrypted Fields:
   ```sql
   -- Sensitive data encrypted
   ALTER TABLE audit_logs
   ADD COLUMN query_encrypted bytea;
   
   -- Encryption function
   CREATE OR REPLACE FUNCTION encrypt_data(data TEXT)
   RETURNS bytea AS $$
   SELECT pgcrypto.encrypt(
       data::bytea,
       get_encryption_key()::bytea,
       'aes'
   )
   $$ LANGUAGE SQL;
   
   -- Usage
   INSERT INTO audit_logs (query_encrypted)
   VALUES (encrypt_data(query_text));
   ```
   
   Redis Encryption:
   ├─ Redis TLS: TLS 1.3 between backend & Redis
   ├─ At rest: Redis snapshots encrypted (RDB)
   ├─ Authentication: Requirepass with strong password
   └─ ACL: Per-user permissions (Redis 6.0+)
   
   Pinecone Encryption:
   ├─ Managed service: Data encrypted by provider
   ├─ Namespace isolation: User data in separate namespaces
   ├─ Metadata encryption: All metadata encrypted
   └─ Key management: Pinecone-managed CMK

3. Key Management
   
   Master Encryption Key:
   ├─ Storage: AWS Secrets Manager
   ├─ Rotation: Quarterly
   ├─ Backup: Georeplicated, encrypted backup
   ├─ Access: Only application service account can retrieve
   └─ Audit: All key access logged
   
   Per-environment Keys:
   ├─ Development: Distinct test key
   ├─ Staging: Distinct staging key
   └─ Production: Distinct production key (highest security)

COMPLIANCE:
✓ Encryption in transit (TLS 1.3)
✓ Encryption at rest (AES-256)
✓ Key management & rotation
✓ Cryptographic algorithm standards
```

---

## ACCESS CONTROL

### Authentication Methods

```
PRIMARY: Email + Password + MFA

Flow:
User Email & Password
   ↓
Validate email format
   ↓
Query PostgreSQL for user
   ↓
Compare password_hash using bcrypt
   ↓
If match: Send MFA challenge
   ↓
User enters TOTP from authenticator app
   ↓
Verify TOTP (valid for 30 seconds)
   ↓
Generate JWT token
   ↓
Return token to client
   ↓
Client includes token in Authorization header: "Bearer {token}"

JWT Token Structure:
{
  "header": {
    "alg": "HS256",
    "typ": "JWT"
  },
  "payload": {
    "sub": "user_123",
    "email": "clinician@hospital.com",
    "role": "clinician",
    "permissions": ["query", "documents_view"],
    "exp": 1674764400,  // Expires in 24 hours
    "iat": 1674678000,  // Issued at
    "jti": "token_123"  // Token ID (for revocation)
  },
  "signature": "HMAC-SHA256(base64(header) + '.' + base64(payload), SECRET_KEY)"
}

Token Validation on Every Request:
├─ Verify signature with SECRET_KEY
├─ Check expiration (exp > now)
├─ Check token not revoked (jti not in revocation list)
├─ Extract user info from payload
└─ Continue if valid, reject if invalid (401)

Logout:
├─ Add token JTI to revocation list in Redis
├─ TTL: Same as token expiration
├─ Clear browser session storage
└─ Invalidates all authenticated requests with that token
```

### OAuth2 Integration (Optional)

```
For enterprise SSO (Okta, Auth0):

Flow:
User clicks "Sign in with Okta"
   ↓
Redirect to Okta authorization endpoint
   ↓
User enters Okta credentials (or uses existing session)
   ↓
Okta redirects back with authorization code
   ↓
Backend exchanges code for access_token + id_token
   ↓
Extract user info from ID token
   ↓
Create or update local user record
   ↓
Generate application JWT token
   ↓
Redirect to app dashboard

Benefits:
✓ Enterprise authentication
✓ Centralized user management
✓ MFA delegated to Okta
✓ Audit trail in Okta
✓ Seamless employee onboarding/offboarding
```

---

## AUDIT & ACCOUNTABILITY

### Audit Logging (Technical)

```
WHAT IS LOGGED:

1. Authentication Events
   ├─ login_success: User successfully authenticated
   ├─ login_failure: Failed login attempt (wrong password)
   ├─ logout: User logged out
   ├─ mfa_enabled: MFA enabled for user
   ├─ mfa_disabled: MFA disabled for user
   └─ password_changed: User changed password

2. Query Events
   ├─ query_submitted: Query received from user
   ├─ query_response: Response generated
   ├─ query_error: Error during query processing
   └─ query_low_confidence: Response confidence below threshold

3. Document Events
   ├─ document_uploaded: Document added by user
   ├─ document_accessed: User viewed document
   ├─ document_deleted: Document removed
   ├─ document_shared: Document shared with other users
   └─ document_permissions_changed: Access permissions modified

4. Admin Events
   ├─ user_created: New user account created
   ├─ user_modified: User properties changed
   ├─ user_deleted: User account deleted
   ├─ role_changed: User role modified
   ├─ permissions_changed: User permissions modified
   └─ system_config_changed: System configuration modified

5. Access Events
   ├─ access_granted: User allowed access to resource
   ├─ access_denied: User denied access (permission check failed)
   ├─ access_revoked: User access removed (e.g., role downgrade)
   └─ unauthorized_attempt: Suspicious access attempt

6. System Events
   ├─ error_occurred: System error
   ├─ rate_limit_exceeded: Rate limit triggered
   ├─ encryption_key_rotated: Master key rotated
   └─ backup_completed: Backup process finished

HOW IT'S STORED:

PostgreSQL audit_logs table:
├─ id (UUID primary key)
├─ timestamp (exact moment in UTC)
├─ user_id (who performed action)
├─ action (action type)
├─ query (if applicable, encrypted)
├─ response (if applicable, encrypted)
├─ status (success/failure)
├─ error_message (if failure)
├─ ip_address (source IP)
├─ user_agent (browser/client info)
├─ session_id (to link related actions)
├─ resource_id (what was affected)
├─ resource_type (document, user, etc.)
├─ change_details (what changed)
└─ affected_fields (JSON of modified fields)

Example Queries:

-- All actions by user in last 7 days
SELECT * FROM audit_logs
WHERE user_id = :user_id
  AND timestamp >= NOW() - INTERVAL '7 days'
ORDER BY timestamp DESC;

-- Failed access attempts
SELECT * FROM audit_logs
WHERE status = 'failure'
  AND action LIKE 'access_%'
  AND timestamp >= NOW() - INTERVAL '24 hours'
ORDER BY timestamp DESC;

-- Document access history
SELECT * FROM audit_logs
WHERE action = 'document_accessed'
  AND resource_id = :document_id
ORDER BY timestamp DESC;

-- Admin actions (privileged monitoring)
SELECT * FROM audit_logs
WHERE action IN ('user_created', 'user_deleted', 'role_changed')
ORDER BY timestamp DESC;

RETENTION POLICY:
├─ Retention period: 7 years (HIPAA minimum)
├─ Immutable: Cannot modify audit logs after creation
├─ Immutable enforcement: Database-level triggers prevent updates
├─ Backup: Daily encrypted backups (7-year retention)
└─ Deletion: Automated purge after 7 years

QUERY EXAMPLE (with authorization):
@app.get("/api/admin/audit-logs")
@require_auth(role="admin")
async def get_audit_logs(
    user_id: Optional[str] = None,
    action: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = 1000
):
    # Fetch audit logs based on filters
    # Only admin can access
    logs = db.query(AuditLog).filter(
        (AuditLog.user_id == user_id) if user_id else True,
        (AuditLog.action == action) if action else True,
        (AuditLog.timestamp >= start_date) if start_date else True,
        (AuditLog.timestamp <= end_date) if end_date else True
    ).order_by(AuditLog.timestamp.desc()).limit(limit).all()
    
    return {"logs": logs}
```

### Monitoring & Alerts

```
REAL-TIME MONITORING:

1. Suspicious Activity Detection
   ├─ Multiple failed logins (>5 in 1 hour) → Alert
   ├─ Unusual access pattern (night access for daytime user) → Alert
   ├─ Access to documents outside normal scope → Alert
   ├─ Bulk downloads of documents → Alert
   └─ Admin actions outside normal hours → Alert

2. Performance Monitoring
   ├─ Query latency > 5 seconds → Alert
   ├─ Error rate > 1% → Alert
   ├─ Vector DB unavailable → Alert
   └─ Database connection pool exhausted → Alert

3. Security Monitoring
   ├─ Encryption key access → Log + Alert
   ├─ Failed auth attempts spike → Alert
   ├─ Rate limiting triggered (many requests) → Alert
   └─ Database backup failure → Alert

ALERTING CHANNELS:
├─ Email: Critical alerts to security team
├─ Slack: Warnings to ops channel
├─ PagerDuty: Urgent alerts (24/7 on-call)
└─ CloudWatch: Metrics dashboard
```

---

## DATA BREACH RESPONSE

### Breach Notification Plan

```
IF BREACH OCCURS:

Within 24 hours:
1. Activate incident response team
   ├─ CISO (Chief Information Security Officer)
   ├─ Legal counsel
   ├─ Security engineers
   └─ System administrators

2. Investigate breach
   ├─ What data was exposed? (PHI, scope)
   ├─ How was it exposed? (vulnerability, error)
   ├─ When was it exposed? (discovery date, duration)
   ├─ Who was affected? (number of individuals)
   └─ Root cause analysis

3. Contain the breach
   ├─ Isolate affected systems
   ├─ Reset exposed credentials
   ├─ Invalidate tokens/sessions
   └─ Enable 2FA requirements

Within 72 hours:
4. Notify affected individuals
   ├─ Direct email/letter with:
   │  ├─ Date of breach
   │  ├─ Type of information exposed
   │  ├─ Steps they should take
   │  ├─ Free credit monitoring (if financial data)
   │  └─ Contact information for questions
   └─ Offer 24-month identity protection service

5. Notify regulatory authorities
   ├─ HHS (Health & Human Services)
   ├─ State attorneys general
   └─ Media notification (if >500 affected)

6. Document everything
   ├─ Detailed incident report
   ├─ Timeline of events
   ├─ Remediation actions
   └─ Preventive measures implemented

Post-Incident:
7. Conduct review
   ├─ Root cause analysis
   ├─ Process improvements
   ├─ System hardening
   └─ Additional monitoring

8. Communicate status
   ├─ Update patients monthly (while under investigation)
   ├─ Provide status of remediation efforts
   └─ Annual report of breach (if >500 individuals)
```

### Backup & Recovery

```
BACKUP STRATEGY:

Frequency:
├─ PostgreSQL: Hourly backups (24-hour retention) + Daily (30-day) + Weekly (90-day)
├─ Redis: Daily backups (to S3, 30-day retention)
├─ Documents: Continuous (object versioning enabled)
└─ Encryption keys: Quarterly copies to secure vault

Backup Storage:
├─ Primary: AWS S3 with versioning enabled
├─ Backup: Georeplicated to different region (cross-region replication)
├─ Encryption: All backups encrypted with master key
└─ Access: Restricted to backup/recovery processes only

Recovery Time Objective (RTO):
├─ PostgreSQL: <1 hour recovery from any point-in-time
├─ Redis: <10 minutes recovery
├─ Documents: <5 minutes recovery

Recovery Point Objective (RPO):
├─ PostgreSQL: <1 hour data loss (hourly backups)
├─ Redis: <1 day data loss (daily backups)
├─ Documents: <1 minute data loss (continuous replication)

DISASTER RECOVERY:

Scenarios:
1. Database corruption
   └─ Restore from point-in-time backup (exact timestamp)

2. Data center outage
   └─ Restore from cross-region backup in 15 minutes

3. Ransomware attack
   └─ Isolate systems, restore from encrypted backup (no ransom payment)

4. Accidental data deletion
   └─ Restore from versioned backup (object versioning in S3)

Testing:
├─ Monthly: Restore test to staging environment
├─ Quarterly: Full disaster recovery drill
├─ Document recovery time in test
└─ Update procedures if issues found
```

---

## COMPLIANCE CHECKLIST

### HIPAA Technical Safeguards

- [ ] Encryption (TLS + AES-256)
- [ ] Access controls (authentication + authorization)
- [ ] Audit logging (all access logged)
- [ ] Integrity controls (checksums, digital signatures)
- [ ] Transmission security (TLS for all communications)
- [ ] System activity review (access logs analyzed)
- [ ] Encryption key management (rotation, access control)

### HIPAA Administrative Safeguards

- [ ] Security management process (documented policies)
- [ ] Assigned security responsibility (designated CISO)
- [ ] Security awareness training (annual for all staff)
- [ ] Contingency planning (disaster recovery tested)
- [ ] Business Associate Agreements (signed with all vendors)
- [ ] Authorized access determination (role-based)

### HIPAA Physical Safeguards

- [ ] Facility access controls (locked server room, cameras)
- [ ] Workstation use policies (password-protected screens)
- [ ] Device and media controls (encrypted devices, secure disposal)
- [ ] Facility security plan (access logs, visitor management)

---

**Document Status**: Complete  
**Last Updated**: January 13, 2026  
**Compliance**: HIPAA + SOC2 Ready  
**Next Review**: Quarterly
