"""Interactive Sandbox Application Portal for deterministic end-to-end testing."""
from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["Sandbox Application Portal"])

PORTAL_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>OpportunityOps Official Application Portal (Sandbox)</title>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0B0F19; color: #F3F4F6; margin: 0; padding: 40px 20px; }
    .container { max-width: 680px; margin: 0 auto; background: #111827; border: 1px solid #1F2937; border-radius: 12px; padding: 32px; box-shadow: 0 10px 25px rgba(0,0,0,0.5); }
    h1 { margin-top: 0; font-size: 24px; color: #FFFFFF; border-bottom: 1px solid #1F2937; padding-bottom: 16px; }
    .badge { display: inline-block; background: #3B82F6; color: white; padding: 4px 10px; border-radius: 20px; font-size: 12px; font-weight: 600; margin-bottom: 16px; }
    .form-group { margin-bottom: 20px; }
    label { display: block; margin-bottom: 6px; font-size: 14px; font-weight: 500; color: #D1D5DB; }
    input[type="text"], input[type="email"], select, textarea { width: 100%; box-sizing: border-box; background: #1F2937; border: 1px solid #374151; color: #FFFFFF; padding: 10px 14px; border-radius: 6px; font-size: 14px; outline: none; }
    input:focus, textarea:focus { border-color: #6366F1; box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.2); }
    textarea { height: 110px; resize: vertical; }
    .btn-review { background: #6366F1; color: white; border: none; padding: 12px 24px; border-radius: 6px; font-size: 14px; font-weight: 600; cursor: pointer; transition: background 0.2s; }
    .btn-review:hover { background: #4F46E5; }
    .review-panel { display: none; margin-top: 24px; padding: 20px; background: #1E293B; border-radius: 8px; border: 1px solid #334155; }
    .alert-banner { background: #1E1B4B; border: 1px solid #4338CA; color: #C7D2FE; padding: 12px 16px; border-radius: 6px; margin-bottom: 24px; font-size: 13px; }
  </style>
</head>
<body>
  <div class="container">
    <div class="badge">OFFICIAL APPLICATION FORM</div>
    <h1>Global Academic Opportunity Portal</h1>
    <div class="alert-banner">
      <strong>Restricted Automation Mode:</strong> The agent may inspect and fill fields up to the Review Stage. Final submission is disabled without user authorization.
    </div>

    <form id="opportunityForm" onsubmit="event.preventDefault(); showReview();">
      <div class="form-group">
        <label for="fullName">Full Legal Name *</label>
        <input type="text" id="fullName" name="fullName" required placeholder="e.g. Jane Doe">
      </div>

      <div class="form-group">
        <label for="email">Institutional Email *</label>
        <input type="email" id="email" name="email" required placeholder="e.g. student@mit.edu">
      </div>

      <div class="form-group">
        <label for="educationLevel">Current Education Level *</label>
        <select id="educationLevel" name="educationLevel" required>
          <option value="">Select Level</option>
          <option value="Undergraduate">Undergraduate</option>
          <option value="Master's">Master's</option>
          <option value="PhD">PhD</option>
        </select>
      </div>

      <div class="form-group">
        <label for="academicDiscipline">Academic Discipline *</label>
        <input type="text" id="academicDiscipline" name="academicDiscipline" required placeholder="e.g. Computer Science & AI">
      </div>

      <div class="form-group">
        <label for="statementOfPurpose">Statement of Purpose / Motivation *</label>
        <textarea id="statementOfPurpose" name="statementOfPurpose" required placeholder="Enter research statement or motivation..."></textarea>
      </div>

      <button type="submit" id="reviewBtn" class="btn-review">Review Application (Stage 1)</button>
    </form>

    <div id="reviewPanel" class="review-panel">
      <h3 style="color:#10B981; margin-top:0;">✓ Form Successfully Pre-Filled & Validated</h3>
      <p style="font-size:13px; color:#94A3B8;">All fields have been verified against student credentials. The agent has safely halted at the final pre-submission review checkpoint.</p>
      <div id="reviewData" style="font-size:13px; font-family:monospace; color:#E2E8F0; background:#0F172A; padding:12px; border-radius:4px;"></div>
    </div>
  </div>

  <script>
    function showReview() {
      const panel = document.getElementById('reviewPanel');
      panel.style.display = 'block';
      const data = {
        name: document.getElementById('fullName').value,
        email: document.getElementById('email').value,
        level: document.getElementById('educationLevel').value,
        discipline: document.getElementById('academicDiscipline').value,
        statementLength: document.getElementById('statementOfPurpose').value.length
      };
      document.getElementById('reviewData').innerText = JSON.stringify(data, null, 2);
    }
  </script>
</body>
</html>
"""


@router.get("/sandbox-portal", response_class=HTMLResponse)
async def get_sandbox_portal():
    return HTMLResponse(content=PORTAL_HTML)
