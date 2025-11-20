# Core Database

This directory contains the UDA-Hub internal platform database.

## Database: `udahub.db`

Created by running `02_core_db_setup.ipynb`.

### Tables

**Accounts**
- Account information for clients using UDA-Hub
- CultPass is the main account

**Users**
- Internal user records (mapped to external client users)
- Links external_user_id to internal user_id

**Tickets**
- Support ticket records
- Links to users and accounts

**TicketMetadata**
- Ticket status, issue type, tags
- Updated as tickets are processed

**TicketMessages**
- Conversation history for tickets
- Roles: user, agent, ai, system

**Knowledge**
- Knowledge base articles for RAG
- 14+ articles covering various support topics

### Setup

Run the setup notebook to initialize:

```bash
jupyter notebook 02_core_db_setup.ipynb
```

This will:
1. Create the database schema
2. Add CultPass account
3. Load knowledge articles from `data/external/cultpass_articles.jsonl`
4. Create sample ticket for testing

### Knowledge Base Expansion

The knowledge base includes 14 articles:

**Original (4 articles)**:
- How to Reserve a Spot for an Event
- What's Included in a CultPass Subscription
- How to Cancel or Pause a Subscription
- How to Handle Login Issues

**Added (10 articles)**:
- Technical: App crashes, notifications, QR code issues
- Billing: Payment failures, refund policy, billing cycles
- Account: Profile updates, account deletion
- Experience: Premium vs basic, cancellation policy

### Vector Store

Knowledge articles are indexed in FAISS vector store:
- Location: `data/vector_stores/knowledge_base/`
- Auto-initialized on first use
- Can be refreshed with `refresh_vector_store()`

### Notes

- Database is excluded from git (.gitignore)
- Must be recreated when setting up project
- Contains test data only (not production)
