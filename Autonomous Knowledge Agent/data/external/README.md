# External Data

This directory contains external client data for CultPass.

## Database: `cultpass.db`

Created by running `01_external_db_setup.ipynb`.

This simulates CultPass's internal database that UDA-Hub integrates with via MCP tools.

### Tables

**Users**
- CultPass customer accounts
- 6 test users with varied profiles

**Subscriptions**
- Subscription records (one per user)
- Tiers: basic (4/month), premium (8/month)
- Status: active, cancelled

**Experiences**
- Cultural events and activities
- 7 diverse experiences (museums, concerts, tours, etc.)
- Premium and basic options

**Reservations**
- User reservations for experiences
- Linked to users and experiences
- Status: reserved, cancelled, completed

### Data Files

**`cultpass_users.jsonl`**
- Source data for user creation
- 6 test users with realistic profiles

**`cultpass_experiences.jsonl`**
- Source data for experience creation
- 7 cultural experiences in Brazil

**`cultpass_articles.jsonl`**
- Knowledge base articles (14 total)
- Support documentation for various topics
- Loaded into UDA-Hub core database

### Setup

Run the setup notebook to initialize:

```bash
jupyter notebook 01_external_db_setup.ipynb
```

This will:
1. Create the database schema
2. Load users from JSONL
3. Load experiences from JSONL
4. Create subscriptions for all users
5. Create sample reservations

### Test Users

| User ID | Name | Email | Status | Subscription |
|---------|------|-------|--------|--------------|
| a4ab87 | Alice Kingsley | alice.kingsley@wonderland.com | Blocked | Cancelled |
| f556c0 | Bob Stone | bob.stone@granite.com | Active | Active/Basic |
| 88382b | Cathy Bloom | cathy.bloom@florals.org | Active | Active/Premium |
| 888fb2 | David Noir | david.noir@shadowmail.com | Blocked | Active/Basic |
| f1f10d | Eva Green | eva.green@ecosoul.net | Active | Cancelled/Basic |
| e6376d | Frank Ocean | frank.ocean@seawaves.io | Active | Cancelled/Premium |

### MCP Integration

The CultPass tools server (`agentic/tools/cultpass_tools_server.py`) interfaces with this database to provide:
- User lookups
- Subscription management
- Reservation operations
- Experience availability checks

### Notes

- Database is excluded from git (.gitignore)
- Simulates external client system
- Read/write operations via MCP tools only
- Not accessed directly by agents
