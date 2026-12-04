<%@ page contentType="text/html;charset=UTF-8" language="java" isErrorPage="true" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Something went wrong – ${clinicName}</title>
  <link rel="stylesheet" href="${pageContext.request.contextPath}/css/style.css">
</head>
<body>
<main class="auth-main" style="min-height:100vh">
  <div class="auth-card">
    <h2>Something went wrong</h2>
    <div class="alert alert-error" role="alert">
      <c:out value="${empty error ? 'This service is temporarily unavailable, please try again' : error}"/>
    </div>
    <p class="switch"><a href="${pageContext.request.contextPath}/index.jsp">Back to doctors</a></p>
  </div>
</main>
</body>
</html>
