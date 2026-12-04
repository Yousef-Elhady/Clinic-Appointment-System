<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Create account – ${clinicName}</title>
  <link rel="stylesheet" href="${pageContext.request.contextPath}/css/style.css">
</head>
<body>
<div class="auth-shell">
  <aside class="auth-side">
    <h1><c:out value="${clinicName}"/></h1>
    <p>Create an account to book appointments. Add your insurance plan to see what it covers.</p>
    <small>Private clinic booking system</small>
  </aside>
  <main class="auth-main">
    <div class="auth-card">
      <h2>Create account</h2>

      <c:if test="${not empty error}">
        <div class="alert alert-error" role="alert"><c:out value="${error}"/></div>
      </c:if>

      <form method="post" action="${pageContext.request.contextPath}/register">
        <label for="name">Full name</label>
        <input id="name" name="name" type="text" required maxlength="100" autocomplete="name"
               value="<c:out value='${f_name}'/>">

        <label for="email">Email</label>
        <input id="email" name="email" type="email" required maxlength="100" autocomplete="email"
               value="<c:out value='${f_email}'/>">

        <label for="phone">Phone</label>
        <input id="phone" name="phone" type="tel" required inputmode="numeric"
               pattern="01[0-9]{9}" maxlength="11" autocomplete="tel"
               title="11 digits, starting with 01"
               value="<c:out value='${f_phone}'/>">
        <div class="hint">11 digits, starting with 01</div>

        <label for="password">Password</label>
        <input id="password" name="password" type="password" required minlength="6"
               autocomplete="new-password">
        <div class="hint">At least 6 characters</div>

        <label for="insurance_plan_code">Insurance plan</label>
        <select id="insurance_plan_code" name="insurance_plan_code">
          <option value=""      ${empty f_plan ? 'selected' : ''}>None</option>
          <option value="BASIC" ${f_plan == 'BASIC' ? 'selected' : ''}>BASIC</option>
          <option value="GOLD"  ${f_plan == 'GOLD'  ? 'selected' : ''}>GOLD</option>
          <option value="STAFF" ${f_plan == 'STAFF' ? 'selected' : ''}>STAFF</option>
        </select>

        <button type="submit">Create account</button>
      </form>

      <p class="switch">Already registered? <a href="${pageContext.request.contextPath}/login.jsp">Log in</a></p>
    </div>
  </main>
</div>
</body>
</html>
