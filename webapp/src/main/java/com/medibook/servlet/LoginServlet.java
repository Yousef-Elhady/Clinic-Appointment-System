package com.medibook.servlet;

import com.google.gson.JsonObject;
import com.medibook.util.ApiClient;
import com.medibook.util.AppConfig;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

import java.io.IOException;

@WebServlet("/login")
public class LoginServlet extends HttpServlet {
    /** Session attribute names, shared with Member 5 and the other servlets. */
    public static final String SESSION_PATIENT_ID = "patient_id";
    public static final String SESSION_PATIENT_NAME = "patient_name";

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.getRequestDispatcher("/login.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        String email = req.getParameter("email") == null ? "" : req.getParameter("email").trim();
        String password = req.getParameter("password") == null ? "" : req.getParameter("password");
        req.setAttribute("f_email", email);

        if (email.isEmpty() || password.isEmpty()) {
            fail(req, resp, "Please enter your email and password.");
            return;
        }

        JsonObject body = new JsonObject();
        body.addProperty("email", email);
        body.addProperty("password", password);

        try {
            ApiClient.Result r = ApiClient.postJson(
                    AppConfig.patientServiceUrl() + "/api/patients/login", body);

            if (r.status == 200) {
                JsonObject json = r.json();
                if (!json.has("patient_id")) {
                    fail(req, resp, "Unexpected response from the Patient Service.");
                    return;
                }
                // New session on login (prevents session fixation)
                HttpSession old = req.getSession(false);
                if (old != null) old.invalidate();
                HttpSession session = req.getSession(true);
                session.setAttribute(SESSION_PATIENT_ID, json.get("patient_id").getAsInt());
                session.setAttribute(SESSION_PATIENT_NAME,
                        json.has("name") ? json.get("name").getAsString() : "");

                resp.sendRedirect(req.getContextPath() + "/index.jsp");
                return;
            }
            // 400 VALIDATION_ERROR / 401 INVALID_CREDENTIALS / 503 ...
            fail(req, resp, r.errorMessage());
        } catch (IOException e) {
            fail(req, resp, ApiClient.UNAVAILABLE_MSG);
        }
    }

    private void fail(HttpServletRequest req, HttpServletResponse resp, String msg)
            throws ServletException, IOException {
        req.setAttribute("error", msg);
        req.getRequestDispatcher("/login.jsp").forward(req, resp);
    }
}
