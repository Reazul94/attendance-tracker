// Google Apps Script for AttendX Easy Cloud Auto-Sync (Google Sheets)
// 1. Create a Google Sheet -> Extensions -> Apps Script
// 2. Paste this code -> Save -> Deploy -> New deployment -> Web app
// 3. Execute as: Me | Who has access: Anyone -> Deploy -> Copy Web app URL

function getSyncSheet_() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sheet = ss.getSheetByName("AttendX_Sync");
  if (!sheet) {
    sheet = ss.insertSheet("AttendX_Sync");
    sheet.appendRow(["SyncCode", "UpdatedAt", "DataJSON"]);
  }
  return sheet;
}

function doGet(e) {
  var code = (e && e.parameter && e.parameter.code) ? String(e.parameter.code).trim() : "";
  if (!code) {
    return ContentService.createTextOutput("{}").setMimeType(ContentService.MimeType.JSON);
  }
  var sheet = getSyncSheet_();
  var rows = sheet.getDataRange().getValues();
  for (var i = 1; i < rows.length; i++) {
    if (String(rows[i][0]) === code) {
      return ContentService.createTextOutput(String(rows[i][2] || "{}")).setMimeType(ContentService.MimeType.JSON);
    }
  }
  return ContentService.createTextOutput("null").setMimeType(ContentService.MimeType.JSON);
}

function doPost(e) {
  var payload = JSON.parse(e.postData.contents);
  var code = String(payload.code || "").trim();
  var dataStr = JSON.stringify(payload.data || {});
  var updatedAt = (payload.data && payload.data.updatedAt) ? String(payload.data.updatedAt) : new Date().toISOString();
  if (!code) {
    return ContentService.createTextOutput(JSON.stringify({ ok: false, error: "Missing code" })).setMimeType(ContentService.MimeType.JSON);
  }
  var sheet = getSyncSheet_();
  var rows = sheet.getDataRange().getValues();
  for (var i = 1; i < rows.length; i++) {
    if (String(rows[i][0]) === code) {
      sheet.getRange(i + 1, 2).setValue(updatedAt);
      sheet.getRange(i + 1, 3).setValue(dataStr);
      return ContentService.createTextOutput(JSON.stringify({ ok: true })).setMimeType(ContentService.MimeType.JSON);
    }
  }
  sheet.appendRow([code, updatedAt, dataStr]);
  return ContentService.createTextOutput(JSON.stringify({ ok: true })).setMimeType(ContentService.MimeType.JSON);
}
