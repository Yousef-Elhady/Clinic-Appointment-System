<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Log in – ${clinicName}</title>
  <link rel="stylesheet" href="${pageContext.request.contextPath}/css/style.css">
</head>
<body>
<div class="auth-shell">
  <aside class="auth-side">
    <h1><c:out value="${clinicName}"/></h1>
    <p>Book a doctor, see your price up front, and manage your appointments in one place.</p>
    <small>Private clinic booking system</small>
  </aside>
  <main class="auth-main">
    <div class="auth-card">
      <h2>Log in</h2>

      <c:if test="${param.registered == '1'}">
        <div class="alert alert-ok" role="status">Account created. Log in to continue.</div>
      </c:if>
      <c:if test="${param.loggedout == '1'}">
        <div class="alert alert-ok" role="status">You have been logged out.</div>
      </c:if>
      <c:if test="${not empty error}">
        <div class="alert alert-error" role="alert"><c:out value="${error}"/></div>
      </c:if>

      <form method="post" action="${pageContext.request.contextPath}/login">
        <label for="email">Email</label>
        <input id="email" name="email" type="email" required autocomplete="email"
               value="<c:out value='${f_email}'/>">

        <label for="password">Password</label>
        <input id="password" name="password" type="password" required autocomplete="current-password">

        <button type="submit">Log in</button>
      </form>

      <p class="switch">New patient? <a href="${pageContext.request.contextPath}/register.jsp">Create an account</a></p>
    </div>
  </main>
</div>
</body>
</html>
