<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fmt" uri="jakarta.tags.fmt" %>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Booking confirmed - MediBook</title>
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
    <h1>Appointment #<c:out value="${booking.appointment_id}"/></h1>
    <p class="sub">Status: <span class="badge"><c:out value="${booking.status}"/></span></p>

    <div class="date-block">
        <h3>Visit details</h3>
        <p><strong>Doctor:</strong> <c:out value="${booking.doctor.name}"/></p>
        <p><strong>Room:</strong> <c:out value="${booking.doctor.room}"/></p>
        <p><strong>Date:</strong> <c:out value="${booking.slot.slot_date}"/></p>
        <p><strong>Time:</strong> <c:out value="${booking.slot.start_time}"/></p>
    </div>

    <div class="date-block">
        <h3>Payment</h3>
        <p><strong>Total to pay:</strong>
            <fmt:formatNumber value="${booking.invoice.total}" minFractionDigits="2" maxFractionDigits="2"/> EGP</p>
        <p><strong>Notification:</strong>
            <c:choose>
                <c:when test="${booking.notification == 'SENT'}">Confirmation sent</c:when>
                <c:otherwise>Could not be sent (your booking is still confirmed)</c:otherwise>
            </c:choose>
        </p>
    </div>

    <a class="btn" href="${pageContext.request.contextPath}/doctors">Back to doctors</a>
</div>
</body>
</html>