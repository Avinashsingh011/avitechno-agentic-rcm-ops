/**
 * Example only. Keep patient information out of this demo.
 * Configure Script Properties: RCM_API_URL and RCM_API_KEY.
 * Call from a deliberate, owner-approved workflow after validating source access.
 */
function submitSyntheticDenialCase() {
  const props = PropertiesService.getScriptProperties();
  const apiUrl = props.getProperty('RCM_API_URL');
  const apiKey = props.getProperty('RCM_API_KEY');
  if (!apiUrl) throw new Error('Set RCM_API_URL in Script Properties.');

  const payload = {
    claim_id: 'CLM-900010',
    payer: 'Example Health',
    denial_code: 'CO-16',
    reason: 'Authorization number missing',
    amount: 950.00
  };
  const headers = { 'Content-Type': 'application/json' };
  if (apiKey) headers['X-API-Key'] = apiKey;

  const response = UrlFetchApp.fetch(apiUrl.replace(/\/$/, '') + '/api/cases/intake', {
    method: 'post',
    contentType: 'application/json',
    headers: headers,
    payload: JSON.stringify(payload),
    muteHttpExceptions: true
  });
  const status = response.getResponseCode();
  if (status < 200 || status >= 300) {
    throw new Error('RCM Ops returned HTTP ' + status + ': ' + response.getContentText());
  }
  console.log('Queued for human review: ' + response.getContentText());
}
