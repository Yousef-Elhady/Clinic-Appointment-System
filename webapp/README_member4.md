# Member 4 – JSP Authentication

Files: register.jsp, login.jsp, RegisterServlet, LoginServlet (+ LogoutServlet, AuthFilter, error.jsp).

Session attributes (agree with Member 5): `patient_id` (Integer), `patient_name` (String).

Run: needs Patient Service on :5004. Build with `mvn package`, deploy target/medibook.war to Tomcat 10.x,
open http://localhost:8080/medibook/login.jsp
