import { NextResponse } from 'next/server';
import { execSync } from 'child_process';
import path from 'path';
import fs from 'fs';

export async function GET(req: Request) {
  try {
    const { searchParams } = new URL(req.url);
    const userId = searchParams.get('userId');
    if (!userId) {
      return NextResponse.json(null);
    }

    const dbPath = path.resolve(process.cwd(), '../backend/database.db');
    if (!fs.existsSync(dbPath)) {
      return NextResponse.json(null);
    }

    // Query database using a quick python script
    const pyScript = `import sqlite3, json, sys
conn = sqlite3.connect(sys.argv[1])
cursor = conn.cursor()
try:
    cursor.execute("SELECT name, language_preference, facts, last_interaction FROM users WHERE user_id = ?", (sys.argv[2],))
    row = cursor.fetchone()
    if row:
        name, lang_pref, facts_json, last_interaction = row
        try:
            facts = json.loads(facts_json)
        except:
            facts = {}
        print(json.dumps({
            "user_id": sys.argv[2],
            "name": name,
            "language_preference": lang_pref,
            "facts": facts,
            "last_interaction": last_interaction
        }))
    else:
        print("null")
except Exception as e:
    print("null")
finally:
    conn.close()
`;

    // Stringify script safely for execution
    const command = `uv run python -c "import sys; exec(sys.argv[1])" "${pyScript.replace(/"/g, '\\"')}" "${dbPath}" "${userId}"`;
    const output = execSync(command).toString().trim();
    if (output === 'null' || !output) {
      return NextResponse.json(null);
    }
    return NextResponse.json(JSON.parse(output));
  } catch (error) {
    console.error("user-status api error:", error);
    return NextResponse.json(null);
  }
}
