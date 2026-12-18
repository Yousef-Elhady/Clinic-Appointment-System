<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Slots - MediBook</title>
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
    <a class="back" href="${pageContext.request.contextPath}/doctors">&larr; Back to doctors</a>
    <h1>Available slots</h1>
    <c:if test="${not empty doctorName}">
        <p class="sub"><c:out value="${doctorName}"/></p>
    </c:if>

    <c:if test="${not empty error}">
        <div class="alert"><c:out value="${error}"/></div>
    </c:if>

    <c:if test="${empty error and empty grouped}">
        <div class="empty">No available slots for this doctor.</div>
    </c:if>

    <c:forEach var="entry" items="${grouped}">
        <div class="date-block">
            <h3><c:out value="${entry.key}"/></h3>
            <div class="times">
                <c:forEach var="s" items="${entry.value}">
                    <div class="slot">
                        <span class="time"><c:out value="${s.start_time}"/></span>
                        <a class="btn" href="${pageContext.request.contextPath}/book?slot_id=${s.slot_id}&doctor_id=${doctorId}">Book</a>
                    </div>
                </c:forEach>
            </div>
        </div>
    </c:forEach>
</div>
</body>
</html>