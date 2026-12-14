package com.medibook.servlet;

import com.google.gson.JsonObject;
import com.medibook.util.ApiClient;
import com.medibook.util.AppConfig;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;

import java.io.IOException;

@WebServlet("/confirm-booking")
public class BookServlet extends HttpServlet {

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        int doctorId = QuoteServlet.toId(req.getParameter("doctor_id"));
        int slotId = QuoteServlet.toId(req.getParameter("slot_id"));
        String reason = req.getParameter("reason") == null ? "" : req.getParameter("reason").trim();
        Integer patientId = (Integer) req.getSession().getAttribute(LoginServlet.SESSION_PATIENT_ID);

        if (doctorId < 0 || slotId < 0) {
            QuoteServlet.fail(req, resp, "Please choose a valid doctor and slot.");
            return;
        }
        if (reason.isEmpty()) {
            backToForm(req, resp, doctorId, slotId, "Please enter the reason for your visit.");
            return;
        }

        JsonObject body = new JsonObject();
        body.addProperty("patient_id", patientId);
        body.addProperty("doctor_id", doctorId);
        body.addProperty("slot_id", slotId);
        body.addProperty("reason", reason);

        try {
            ApiClient.Result r = ApiClient.postJson(
                    AppConfig.get("service.appointment.url") + "/api/appointments/book", body);

            if (r.status == 201 || r.status == 200) {
                req.setAttribute("booking", QuoteServlet.toMap(r.json()));
                req.getRequestDispatcher("/confirmation.jsp").forward(req, resp);
            } else if (r.status == 400) {
                backToForm(req, resp, doctorId, slotId, r.errorMessage());
            } else {
                // 404, 409 SLOT_NOT_AVAILABLE, 503 ...
                QuoteServlet.fail(req, resp, r.errorMessage());
            }
        } catch (IOException e) {
            QuoteServlet.fail(req, resp, ApiClient.UNAVAILABLE_MSG);
        } catch (RuntimeException e) {
            QuoteServlet.fail(req, resp, "Unexpected response from the Appointment Service.");
        }
    }

    private void backToForm(HttpServletRequest req, HttpServletResponse resp,
                            int doctorId, int slotId, String msg) throws ServletException, IOException {
        String err = QuoteServlet.loadBookingData(req, doctorId, slotId);
        if (err != null) {
            QuoteServlet.fail(req, resp, err);
            return;
        }
        req.setAttribute("error", msg);
        req.getRequestDispatcher("/book.jsp").forward(req, resp);
    }
}