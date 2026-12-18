package com.medibook.servlet;

import com.medibook.util.ApiClient;
import com.medibook.util.AppConfig;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;

import java.io.IOException;

@WebServlet("/cancel")
public class CancelServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        resp.sendRedirect(req.getContextPath() + "/my-appointments");   // cancel is POST only
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        int id = QuoteServlet.toId(req.getParameter("appointment_id"));
        HttpSession session = req.getSession();
        Integer patientId = (Integer) session.getAttribute(LoginServlet.SESSION_PATIENT_ID);

        if (id < 0) {
            QuoteServlet.fail(req, resp, "Invalid appointment.");
            return;
        }

        String base = AppConfig.get("service.appointment.url") + "/api/appointments/" + id;
        try {
            // ownership check
            ApiClient.Result g = ApiClient.get(base);
            if (g.status != 200) {
                QuoteServlet.fail(req, resp, g.errorMessage());
                return;
            }
            if (g.json().get("patient_id").getAsInt() != patientId) {
                QuoteServlet.fail(req, resp, "You can only cancel your own appointments.");
                return;
            }

            // cancel
            ApiClient.Result r = ApiClient.put(base + "/cancel");
            if (r.status == 200) {
                session.setAttribute("flash", "Appointment #" + id + " was cancelled.");
            } else if (r.status == 409) {
                session.setAttribute("flashError", r.errorMessage());   // e.g. already cancelled
            } else {
                QuoteServlet.fail(req, resp, r.errorMessage());
                return;
            }
            resp.sendRedirect(req.getContextPath() + "/my-appointments");
        } catch (IOException e) {
            QuoteServlet.fail(req, resp, ApiClient.UNAVAILABLE_MSG);
        } catch (RuntimeException e) {
            QuoteServlet.fail(req, resp, "Unexpected response from the Appointment Service.");
        }
    }
}