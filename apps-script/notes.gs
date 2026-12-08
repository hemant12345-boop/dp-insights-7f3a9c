/**
 * Shared 12-hour notepad for the dashboard.
 *
 * Free, no card, no limits that matter. Backed by one Google Sheet.
 * Notes older than TTL_HOURS stop showing and get swept on the next read.
 *
 * SETUP
 *  1. sheets.new  ->  name it "Bailey dashboard notes"
 *  2. Row 1 headers:  ts | author | text | done
 *  3. Copy the sheet id out of the URL into SHEET_ID below
 *     (.../spreadsheets/d/THIS_PART/edit)
 *  4. Extensions > Apps Script, paste this file in, Save
 *  5. Deploy > New deployment > Web app
 *       Execute as:      Me
 *       Who has access:  Anyone
 *  6. Copy the /exec URL into NOTES_URL in index.html
 *
 * Re-deploy as a NEW VERSION any time you edit this file.
 */

var SHEET_ID = 'PASTE_YOUR_SHEET_ID_HERE';
var TTL_HOURS = 12;
var MAX_LEN = 500;

function sheet_() {
  return SpreadsheetApp.openById(SHEET_ID).getSheets()[0];
}

function json_(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

/** Drop expired rows, return the live ones. */
function sweep_() {
  var sh = sheet_();
  var last = sh.getLastRow();
  if (last < 2) return [];

  var rows = sh.getRange(2, 1, last - 1, 4).getValues();
  var cutoff = Date.now() - TTL_HOURS * 3600 * 1000;
  var live = [];
  var dead = [];

  for (var i = 0; i < rows.length; i++) {
    var ts = new Date(rows[i][0]).getTime();
    if (!ts || ts < cutoff) {
      dead.push(i + 2);
    } else {
      live.push({
        row: i + 2,
        ts: ts,
        author: String(rows[i][1] || 'bailey'),
        text: String(rows[i][2] || ''),
        done: rows[i][3] === true || String(rows[i][3]).toUpperCase() === 'TRUE'
      });
    }
  }

  // delete bottom-up so indexes stay valid
  for (var d = dead.length - 1; d >= 0; d--) sh.deleteRow(dead[d]);

  return live;
}

function doGet() {
  try {
    var live = sweep_();
    return json_({ ok: true, ttlHours: TTL_HOURS, notes: live });
  } catch (err) {
    return json_({ ok: false, error: String(err) });
  }
}

function doPost(e) {
  try {
    var body = JSON.parse(e.postData.contents || '{}');
    var action = body.action || 'add';
    var sh = sheet_();

    if (action === 'add') {
      var text = String(body.text || '').trim().slice(0, MAX_LEN);
      if (!text) return json_({ ok: false, error: 'empty' });
      var author = body.author === 'hemant' ? 'hemant' : 'bailey';
      sh.appendRow([new Date(), author, text, false]);

    } else if (action === 'toggle' || action === 'delete') {
      // match on timestamp so a stale row number can't hit the wrong note
      var target = Number(body.ts);
      var last = sh.getLastRow();
      if (last >= 2) {
        var vals = sh.getRange(2, 1, last - 1, 4).getValues();
        for (var i = 0; i < vals.length; i++) {
          if (new Date(vals[i][0]).getTime() === target) {
            if (action === 'delete') sh.deleteRow(i + 2);
            else sh.getRange(i + 2, 4).setValue(!(vals[i][3] === true));
            break;
          }
        }
      }
    }

    return json_({ ok: true, ttlHours: TTL_HOURS, notes: sweep_() });
  } catch (err) {
    return json_({ ok: false, error: String(err) });
  }
}
