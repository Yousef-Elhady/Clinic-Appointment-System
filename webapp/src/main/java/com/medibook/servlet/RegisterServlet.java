package com.medibook.servlet;

import com.google.gson.JsonObject;
import com.medibook.util.ApiClient;
import com.medibook.util.AppConfig;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;
import java.util.Set;

@WebServlet("/register")
public class RegisterServlet extends HttpServlet {
    private static final Set<String> PLANS = Set.of("BASIC", "GOLD", "STAFF");

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.getRequestDispatcher("/register.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        String name = trim(req.getParameter("name"));
        String email = trim(req.getParameter("email"));
        String phone = trim(req.getParameter("phone"));
        String password = req.getParameter("password") == null ? "" : req.getParameter("password");
        String plan = trim(req.getParameter("insurance_plan_code"));

        // Keep what the user typed (never the password) so the form can be refilled
        req.setAttribute("f_name", name);
        req.setAttribute("f_email", email);
        req.setAttribute("f_phone", phone);
        req.setAttribute("f_plan", plan);

        // Light client-side-style check; the Patient Service is the real validator.
        if (name.isEmpty() || email.isEmpty() || phone.isEmpty() || password.isEmpty()) {
            fail(req, resp, "Please fill in all required fields.");
            return;
        }
        if (!plan.isEmpty() && !PLANS.contains(plan)) {
            fail(req, resp, "Please choose a valid insurance plan.");
            return;
        }

        // Build JSON with Gson (never String.format)
        JsonObject body = new JsonObject();
        body.addProperty("name", name);
        body.addProperty("email", email);
        body.addProperty("phone", phone);
        body.addProperty("password", password);
        if (!plan.isEmpty()) {                       // "None" => leave the field out
            body.addProperty("insurance_plan_code", plan);
        }

        try {
            ApiClient.Result r = ApiClient.postJson(
                    AppConfig.patientServiceUrl() + "/api/patients/register", body);

            if (r.status == 201) {
                resp.sendRedirect(req.getContextPath() + "/login.jsp?registered=1");
                return;
            }
            // 400 VALIDATION_ERROR, 409 EMAIL_EXISTS, 503 SERVICE_UNAVAILABLE, ...
            fail(req, resp, r.errorMessage());
        } catch (IOException e) {
            fail(req, resp, ApiClient.UNAVAILABLE_MSG);
        }
    }

    private void fail(HttpServletRequest req, HttpServletResponse resp, String msg)
            throws ServletException, IOException {
        req.setAttribute("error", msg);
        req.getRequestDispatcher("/register.jsp").forward(req, resp);
    }

    private static String trim(String s) { return s == null ? "" : s.trim(); }
}
