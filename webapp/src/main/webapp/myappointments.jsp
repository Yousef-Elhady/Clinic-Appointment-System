<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%--
  myappointments.jsp  (Member 4, Phase 3)

  Data from MyAppointmentsServlet (GET /my-appointments), as REQUEST attributes:
    appointments : list of maps (newest first), each with
                   appointment_id, doctor_name, slot_date (YYYY-MM-DD), start_time (HH:MM), status, reason
                   (an EMPTY list is fine: the page shows "no appointments yet")
    message      : optional success text (e.g. after a cancel)
    error        : optional error text
    rescheduleEnabled : optional, true only if F2 is built (shows a Reschedule button)

  Cancel button: POST /cancel with appointment_id (CancelServlet), only on CONFIRMED rows.
  Demo mode: /myappointments.jsp?mock=1
--%>
<%-- ===== DEMO (remove when MyAppointmentsServlet works) ===== --%>
<c:if test="${requestScope.appointments == null and param.mock == '1'}">
  <c:set var="demo" value="${true}" scope="request"/>
  <c:set var="rescheduleEnabled" value="${param.f2 == '1'}" scope="request"/>
  <c:set var="appointments" scope="request" value="${[
    {'appointment_id': 21, 'doctor_name': 'Dr. Mona Khaled', 'slot_date': '2026-12-27', 'start_time': '10:30', 'status': 'CONFIRMED', 'reason': 'Chest pain check'},
    {'appointment_id': 18, 'doctor_name': 'Dr. Hany Fawzy', 'slot_date': '2026-12-28', 'start_time': '11:00', 'status': 'COMPLETED', 'reason': 'Ear infection'},
    {'appointment_id': 15, 'doctor_name': 'Dr. Salma Adel', 'slot_date': '2026-12-27', 'start_time': '10:00', 'status': 'CANCELLED', 'reason': 'Skin rash'}
  ]}"/>
</c:if>
<%-- ===== END DEMO ===== --%>
<%-- Opened directly: let the servlet load the data --%>
<c:if test="${requestScope.appointments == null}">
  <c:redirect url="/my-appointments"/>
</c:if>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>My appointments - ${clinicName}</title>
  <link rel="stylesheet" href="${pageContext.request.contextPath}/css/medibook-pages.css">
  <link rel="stylesheet" href="${pageContext.request.contextPath}/css/appointments.css">
</head>
<body>
<div class="topbar">
  <span class="brand"><c:out value="${clinicName}"/></span>
  <span>
    <nav aria-label="Main">
      <a href="${pageContext.request.contextPath}/doctors">Doctors</a>
      <a class="current" href="${pageContext.request.contextPath}/my-appointments" aria-current="page">My appointments</a>
      <a href="${pageContext.request.contextPath}/doctor-dashboard">Doctor dashboard</a>
    </nav>
    Welcome, <c:out value="${sessionScope.patient_name}"/>
    <a href="${pageContext.request.contextPath}/logout">Log out</a>
  </span>
</div>

<div class="container">
  <h1>My appointments</h1>
  <p class="sub">Your bookings, newest first. You can cancel a confirmed appointment.</p>

  <c:if test="${demo}">
    <div class="demo-banner">Demo mode: sample data, nothing is sent to the server.</div>
  </c:if>
  <div class="flash" id="flash" role="status" <c:if test="${empty message}">hidden</c:if>><c:out value="${message}"/></div>
  <c:if test="${not empty error}">
    <div class="alert" role="alert"><c:out value="${error}"/></div>
  </c:if>

  <c:choose>
    <c:when test="${empty appointments}">
      <div class="empty-state">
        <p>You have no appointments yet.</p>
        <a class="btn" href="${pageContext.request.contextPath}/doctors">Find a doctor</a>
      </div>
    </c:when>
    <c:otherwise>
      <div class="table-wrap">
        <table class="tbl">
          <thead>
            <tr><th>Doctor</th><th>Date</th><th>Time</th><th>Reason</th><th>Status</th><th>Action</th></tr>
          </thead>
          <tbody>
            <c:forEach var="a" items="${appointments}">
              <tr>
                <td><c:out value="${a.doctor_name}"/></td>
                <td><c:out value="${a.slot_date}"/></td>
                <td><c:out value="${a.start_time}"/></td>
                <td class="reason"><c:out value="${a.reason}"/></td>
                <td><span class="status status-${a.status}"><c:out value="${a.status}"/></span></td>
                <td>
                  <c:if test="${a.status == 'CONFIRMED'}">
                    <div class="row-actions">
                      <form method="post" action="${pageContext.request.contextPath}/cancel" class="js-confirm"
                            data-msg="Cancel your appointment with <c:out value='${a.doctor_name}'/> on <c:out value='${a.slot_date}'/> at <c:out value='${a.start_time}'/>?">
                        <input type="hidden" name="appointment_id" value="<c:out value='${a.appointment_id}'/>">
                        <button class="btn btn-danger btn-sm" type="submit">Cancel</button>
                      </form>
                      <c:if test="${rescheduleEnabled}">
                        <a class="btn btn-outline btn-sm"
                           href="${pageContext.request.contextPath}/reschedule?appointment_id=<c:out value='${a.appointment_id}'/>">Reschedule</a>
                      </c:if>
                    </div>
                  </c:if>
                </td>
              </tr>
            </c:forEach>
          </tbody>
        </table>
      </div>
    </c:otherwise>
  </c:choose>
</div>

<script>
  (function () {
    var demo = ${demo ? 'true' : 'false'};
    var forms = document.querySelectorAll('form.js-confirm');
    for (var i = 0; i < forms.length; i++) {
      forms[i].addEventListener('submit', function (e) {
        if (!window.confirm(this.getAttribute('data-msg'))) { e.preventDefault(); return; }
        if (demo) {
          e.preventDefault();
          var f = document.getElementById('flash');
          f.textContent = 'Demo: the appointment would be cancelled now.';
          f.hidden = false;
          return;
        }
        var b = this.querySelector('button');
        b.disabled = true;                       // no double click
      });
    }
  })();
</script>
</body>
</html>
