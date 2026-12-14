<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fmt" uri="jakarta.tags.fmt" %>
<fmt:setLocale value="en_US"/>
<%--
  book.jsp  (Member 4, Phase 2)

  Data from the servlet (Member 5, QuoteServlet on GET /book), all request attributes:
    doctor : doctor_id, name, specialty, room
    slot   : slot_id, slot_date (YYYY-MM-DD), start_time (HH:MM)
    quote  : consultation_fee, loyalty_discount, insurance_plan, insurance_covered, booking_fee, total
             (same names as Billing POST /api/billing/quote; numbers or numeric strings)
    error  : optional message to show above the form
  The form POSTs doctor_id, slot_id, reason to /confirm-booking (BookServlet).
  The patient_id is NOT in the form: the servlet reads it from the session.

  Demo mode: open /book.jsp?mock=1 to see the page with sample data (no backend needed).
  Delete the block marked DEMO below before the final submission if you prefer.
--%>
<%-- ===== DEMO (remove when QuoteServlet works) ===== --%>
<c:if test="${empty requestScope.quote and param.mock == '1'}">
  <c:set var="demo" value="${true}" scope="request"/>
  <c:set var="doctor" scope="request"
         value="${{'doctor_id': 1, 'name': 'Dr. Mona Khaled', 'specialty': 'Cardiology', 'room': 'A-101'}}"/>
  <c:set var="slot" scope="request"
         value="${{'slot_id': 2, 'slot_date': '2026-12-27', 'start_time': '10:30'}}"/>
  <c:set var="quote" scope="request"
         value="${{'consultation_fee': 600.0, 'loyalty_discount': 60.0, 'insurance_plan': 'GOLD', 'insurance_covered': 432.0, 'booking_fee': 51.0, 'total': 159.0}}"/>
</c:if>
<%-- ===== END DEMO ===== --%>
<%-- Opened directly with nothing to show: send the patient to pick a doctor --%>
<c:if test="${empty requestScope.quote or empty requestScope.doctor or empty requestScope.slot}">
  <c:redirect url="/doctors"/>
</c:if>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Confirm booking - ${clinicName}</title>
  <link rel="stylesheet" href="${pageContext.request.contextPath}/css/medibook-pages.css">
  <link rel="stylesheet" href="${pageContext.request.contextPath}/css/book.css">
</head>
<body>
<div class="topbar">
  <span class="brand"><c:out value="${clinicName}"/></span>
  <span>
    Welcome, <c:out value="${sessionScope.patient_name}"/>
    <a href="${pageContext.request.contextPath}/logout">Log out</a>
  </span>
</div>

<div class="container">
  <a class="back" href="${pageContext.request.contextPath}/slots?doctor_id=${doctor.doctor_id}">&larr; Back to slots</a>
  <h1>Confirm your booking</h1>
  <p class="sub">Check the details and the price, then tell us the reason for your visit.</p>

  <c:if test="${demo}">
    <div class="demo-banner">Demo mode: sample data, nothing is sent to the server.</div>
  </c:if>
  <c:if test="${not empty error}">
    <div class="alert" role="alert"><c:out value="${error}"/></div>
  </c:if>

  <div class="book-grid">
    <section class="panel" aria-labelledby="h-appt">
      <h2 id="h-appt">Appointment</h2>
      <dl class="facts">
        <dt>Doctor</dt><dd><c:out value="${doctor.name}"/></dd>
        <dt>Specialty</dt><dd><c:out value="${doctor.specialty}"/></dd>
        <dt>Room</dt><dd><c:out value="${doctor.room}"/></dd>
        <dt>Date</dt><dd><c:out value="${slot.slot_date}"/></dd>
        <dt>Time</dt><dd><c:out value="${slot.start_time}"/></dd>
      </dl>
    </section>

    <section class="panel" aria-labelledby="h-price">
      <h2 id="h-price">Price</h2>
      <table class="price">
        <tr>
          <td>Consultation fee</td>
          <td class="amt"><fmt:formatNumber value="${quote.consultation_fee}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</td>
        </tr>
        <tr>
          <td>Loyalty discount</td>
          <td class="amt">- <fmt:formatNumber value="${quote.loyalty_discount}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</td>
        </tr>
        <tr>
          <td>Insurance covered
            <div class="note">Plan: <c:out value="${empty quote.insurance_plan ? 'None' : quote.insurance_plan}"/></div>
          </td>
          <td class="amt">- <fmt:formatNumber value="${quote.insurance_covered}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</td>
        </tr>
        <tr>
          <td>Booking fee</td>
          <td class="amt"><fmt:formatNumber value="${quote.booking_fee}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</td>
        </tr>
        <tr class="total">
          <td>Total to pay</td>
          <td class="amt"><fmt:formatNumber value="${quote.total}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</td>
        </tr>
      </table>
    </section>
  </div>

  <form id="bookForm" class="panel reason-box" method="post"
        action="${pageContext.request.contextPath}/confirm-booking" novalidate style="margin-top:16px">
    <input type="hidden" name="doctor_id" value="<c:out value='${doctor.doctor_id}'/>">
    <input type="hidden" name="slot_id" value="<c:out value='${slot.slot_id}'/>">

    <label for="reason">Reason for visit</label>
    <textarea id="reason" name="reason" rows="3" maxlength="255" required
              aria-describedby="reasonHint reasonError"><c:out value="${param.reason}"/></textarea>
    <div class="hint" id="reasonHint"><span id="count">0</span>/255 characters</div>
    <div class="field-error" id="reasonError" role="alert" hidden>Please enter the reason for your visit.</div>

    <div class="actions">
      <button class="btn" id="submitBtn" type="submit">Confirm booking</button>
      <a class="btn btn-outline" href="${pageContext.request.contextPath}/slots?doctor_id=${doctor.doctor_id}">Cancel</a>
    </div>
    <div class="ok-box" id="demoOk" hidden>Demo: the form is valid. In the real flow it is sent to the server now.</div>
  </form>
</div>

<script>
  (function () {
    var demo = ${demo ? 'true' : 'false'};
    var form = document.getElementById('bookForm');
    var reason = document.getElementById('reason');
    var err = document.getElementById('reasonError');
    var count = document.getElementById('count');
    var btn = document.getElementById('submitBtn');

    function updateCount() { count.textContent = reason.value.length; }
    reason.addEventListener('input', function () {
      updateCount();
      if (reason.value.trim() !== '') { err.hidden = true; reason.classList.remove('invalid'); }
    });
    updateCount();

    form.addEventListener('submit', function (e) {
      if (reason.value.trim() === '') {            // empty or spaces only
        e.preventDefault();
        err.hidden = false;
        reason.classList.add('invalid');
        reason.focus();
        return;
      }
      if (demo) {
        e.preventDefault();
        document.getElementById('demoOk').hidden = false;
        return;
      }
      btn.disabled = true;                         // stop a double click booking twice
      btn.textContent = 'Booking...';
    });
  })();
</script>
</body>
</html>
