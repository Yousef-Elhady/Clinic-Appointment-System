<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<c:if test="${empty requestScope.loaded}">
    <jsp:forward page="/doctors"/>
</c:if>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Doctors - MediBook</title>
    <link rel="stylesheet" href="${pageContext.request.contextPath}/css/medibook-pages.css">
</head>
<body>
<div class="topbar">
    <span class="brand">MediBook</span>
    <span>
        Welcome, <c:out value="${sessionScope.patient_name}"/>
        <a href="${pageContext.request.contextPath}/my-appointments">My appointments</a>
        <a href="${pageContext.request.contextPath}/doctor-dashboard">Doctor dashboard</a>
        <a href="${pageContext.request.contextPath}/logout">Log out</a>
    </span>
</div>

<div class="container">
    <h1>Our Doctors</h1>
    <p class="sub">Choose a doctor to see their available time slots.</p>

    <form class="filter" method="get" action="${pageContext.request.contextPath}/doctors">
        <label for="specialty">Specialty</label>
        <select id="specialty" name="specialty">
            <option value="">All</option>
            <c:forEach var="s" items="${specialties}">
                <option value="${s}" ${s == selected ? 'selected' : ''}>${s}</option>
            </c:forEach>
        </select>
        <button class="btn" type="submit">Filter</button>
    </form>

    <c:if test="${not empty error}">
        <div class="alert"><c:out value="${error}"/></div>
    </c:if>

    <c:if test="${empty error and empty doctors}">
        <div class="empty">No doctors found.</div>
    </c:if>

    <div class="grid">
        <c:forEach var="d" items="${doctors}">
            <div class="card">
                <h2><c:out value="${d.name}"/></h2>
                <span class="badge"><c:out value="${d.specialty}"/></span>
                <div class="meta">Room <c:out value="${d.room}"/></div>
                <div class="meta">Consultation fee: <strong><c:out value="${d.fee}"/></strong></div>
                <a class="btn" href="${pageContext.request.contextPath}/slots?doctor_id=${d.doctor_id}">View slots</a>
            </div>
        </c:forEach>
    </div>
</div>
</body>
</html>