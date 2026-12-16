<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%--
  doctor.jsp  (Member 4, Phase 3, feature F1)

  Data from DoctorDashboardServlet (GET /doctor-dashboard), as REQUEST attributes:
    doctors          : list of maps with doctor_id, name          (for the picker)
    selectedDoctorId : the doctor chosen (optional)
    date             : the date chosen, YYYY-MM-DD (optional)
    rows             : null = nothing searched yet; a list (maybe empty) = the day's appointments, each with
                       appointment_id, patient_name, slot_date, start_time, status, reason
    message / error  : optional texts

  Search form:  GET  /doctor-dashboard?doctor_id=..&date=..
  Mark completed: POST /doctor-dashboard with appointment_id, doctor_id, date (CONFIRMED rows only)
  Demo mode: /doctor.jsp?mock=1
--%>
<%-- ===== DEMO (remove when DoctorDashboardServlet works) ===== --%>
<c:if test="${requestScope.doctors == null and param.mock == '1'}">
  <c:set var="demo" value="${true}" scope="request"/>
  <c:set var="doctors" scope="request" value="${[
    {'doctor_id': 1, 'name': 'Dr. Mona Khaled'}, {'doctor_id': 2, 'name': 'Dr. Hany Fawzy'},
    {'doctor_id': 3, 'name': 'Dr. Salma Adel'}, {'doctor_id': 4, 'name': 'Dr. Omar Nabil'},
    {'doctor_id': 5, 'name': 'Dr. Laila Samir'}]}"/>
  <c:set var="selectedDoctorId" value="${1}" scope="request"/>
  <c:set var="date" value="2026-12-27" scope="request"/>
  <c:choose>
    <c:when test="${param['empty'] == '1'}">
      <jsp:useBean id="rows" class="java.util.ArrayList" scope="request"/>
    </c:when>
    <c:otherwise>
      <c:set var="rows" scope="request" value="${[
        {'appointment_id': 21, 'patient_name': 'Sara Ahmed', 'slot_date': '2026-12-27', 'start_time': '10:00', 'status': 'CONFIRMED', 'reason': 'Chest pain check'},
        {'appointment_id': 22, 'patient_name': 'Ali Hassan', 'slot_date': '2026-12-27', 'start_time': '10:30', 'status': 'COMPLETED', 'reason': 'Follow-up'}
      ]}"/>
    </c:otherwise>
  </c:choose>
</c:if>
<%-- ===== END DEMO ===== --%>
<%-- Opened directly: let the servlet load the doctor list --%>
<c:if test="${requestScope.doctors == null}">
  <c:redirect url="/doctor-dashboard"/>
</c:if>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Doctor dashboard - ${clinicName}</title>
  <link rel="stylesheet" href="${pageContext.request.contextPath}/css/medibook-pages.css">
  <link rel="stylesheet" href="${pageContext.request.contextPath}/css/appointments.css">
</head>
<body>
<div class="topbar">
  <span class="brand"><c:out value="${clinicName}"/></span>
  <span>
    <nav aria-label="Main">
      <a href="${pageContext.request.contextPath}/doctors">Doctors</a>
      <a href="${pageContext.request.contextPath}/my-appointments">My appointments</a>
      <a class="current" href="${pageContext.request.contextPath}/doctor-dashboard" aria-current="page">Doctor dashboard</a>
    </nav>
    Welcome, <c:out value="${sessionScope.patient_name}"/>
    <a href="${pageContext.request.contextPath}/logout">Log out</a>
  </span>
</div>

<div class="container">
  <h1>Doctor dashboard</h1>
  <p class="sub">Pick a doctor and a date to see that day's appointments.</p>

  <c:if test="${demo}">
    <div class="demo-banner">Demo mode: sample data, nothing is sent to the server.</div>
  </c:if>
  <div class="flash" id="flash" role="status" <c:if test="${empty message}">hidden</c:if>><c:out value="${message}"/></div>
  <c:if test="${not empty error}">
    <div class="alert" role="alert"><c:out value="${error}"/></div>
  </c:if>

  <form class="filter-form" id="filterForm" method="get" action="${pageContext.request.contextPath}/doctor-dashboard" novalidate>
    <div>
      <label for="doctor_id">Doctor</label>
      <select id="doctor_id" name="doctor_id" required>
        <option value="">Choose a doctor</option>
        <c:forEach var="d" items="${doctors}">
          <option value="<c:out value='${d.doctor_id}'/>" ${d.doctor_id == selectedDoctorId ? 'selected' : ''}><c:out value="${d.name}"/></option>
        </c:forEach>
      </select>
    </div>
    <div>
      <label for="date">Date</label>
      <input id="date" name="date" type="date" required value="<c:out value='${date}'/>">
    </div>
    <button class="btn" type="submit">Show appointments</button>
    <div class="hint" id="filterError" role="alert" style="color:var(--danger)" hidden>Please choose a doctor and a date.</div>
  </form>

  <c:if test="${rows != null}">
    <c:choose>
      <c:when test="${empty rows}">
        <div class="empty-state">No appointments for this doctor on this date.</div>
      </c:when>
      <c:otherwise>
        <div class="table-wrap">
          <table class="tbl">
            <thead>
              <tr><th>Time</th><th>Patient</th><th>Reason</th><th>Status</th><th>Action</th></tr>
            </thead>
            <tbody>
              <c:forEach var="r" items="${rows}">
                <tr>
                  <td><c:out value="${r.start_time}"/></td>
                  <td><c:out value="${r.patient_name}"/></td>
                  <td class="reason"><c:out value="${r.reason}"/></td>
                  <td><span class="status status-${r.status}"><c:out value="${r.status}"/></span></td>
                  <td>
                    <c:if test="${r.status == 'CONFIRMED'}">
                      <form method="post" action="${pageContext.request.contextPath}/doctor-dashboard" class="js-confirm"
                            data-msg="Mark appointment #<c:out value='${r.appointment_id}'/> (<c:out value='${r.patient_name}'/>) as completed?">
                        <input type="hidden" name="appointment_id" value="<c:out value='${r.appointment_id}'/>">
                        <input type="hidden" name="doctor_id" value="<c:out value='${selectedDoctorId}'/>">
                        <input type="hidden" name="date" value="<c:out value='${date}'/>">
                        <button class="btn btn-sm" type="submit">Mark completed</button>
                      </form>
                    </c:if>
                  </td>
                </tr>
              </c:forEach>
            </tbody>
          </table>
        </div>
      </c:otherwise>
    </c:choose>
  </c:if>
</div>

<script>
  (function () {
    var demo = ${demo ? 'true' : 'false'};
    var filter = document.getElementById('filterForm');
    filter.addEventListener('submit', function (e) {
      var ok = document.getElementById('doctor_id').value !== '' && document.getElementById('date').value !== '';
      document.getElementById('filterError').hidden = ok;
      if (!ok) { e.preventDefault(); return; }
      if (demo) { e.preventDefault(); }            // demo: keep showing the sample rows
    });
    var forms = document.querySelectorAll('form.js-confirm');
    for (var i = 0; i < forms.length; i++) {
      forms[i].addEventListener('submit', function (e) {
        if (!window.confirm(this.getAttribute('data-msg'))) { e.preventDefault(); return; }
        if (demo) {
          e.preventDefault();
          var f = document.getElementById('flash');
          f.textContent = 'Demo: the appointment would be marked completed now.';
          f.hidden = false;
          return;
        }
        this.querySelector('button').disabled = true;
      });
    }
  })();
</script>
</body>
</html>
