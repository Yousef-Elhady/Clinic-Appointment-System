package com.medibook.servlet;

import com.google.gson.*;
import com.google.gson.reflect.TypeToken;
import com.medibook.util.ApiClient;
import com.medibook.util.AppConfig;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;

import java.io.IOException;
import java.util.Map;

@WebServlet("/book")
public class QuoteServlet extends HttpServlet {
    private static final Gson GSON = new GsonBuilder()
        .setObjectToNumberStrategy(ToNumberPolicy.LONG_OR_DOUBLE)
        .create();

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        int doctorId = toId(req.getParameter("doctor_id"));
        int slotId = toId(req.getParameter("slot_id"));
        if (doctorId < 0 || slotId < 0) {
            fail(req, resp, "Please choose a valid doctor and slot.");
            return;
        }
        String err = loadBookingData(req, doctorId, slotId);
        if (err != null) {
            fail(req, resp, err);
            return;
        }
        req.getRequestDispatcher("/book.jsp").forward(req, resp);
    }

    /** Sets doctor, slot and quote on the request. Returns an error message, or null if all is fine. */
    static String loadBookingData(HttpServletRequest req, int doctorId, int slotId) {
        Integer patientId = (Integer) req.getSession().getAttribute(LoginServlet.SESSION_PATIENT_ID);
        try {
            ApiClient.Result dr = ApiClient.get(AppConfig.get("service.doctor.url") + "/api/doctors/" + doctorId);
            if (dr.status != 200) return dr.errorMessage();

            ApiClient.Result sr = ApiClient.get(AppConfig.get("service.doctor.url") + "/api/slots/" + slotId);
            if (sr.status != 200) return sr.errorMessage();

            JsonObject slot = sr.json();
            if (!"AVAILABLE".equals(slot.get("status").getAsString()))
                return "Sorry, this slot has already been booked. Please choose another one.";
            if (slot.get("doctor_id").getAsInt() != doctorId)
                return "This slot does not belong to the selected doctor.";

            JsonObject body = new JsonObject();
            body.addProperty("patient_id", patientId);
            body.addProperty("doctor_id", doctorId);
            ApiClient.Result qr = ApiClient.postJson(AppConfig.get("service.billing.url") + "/api/billing/quote", body);
            if (qr.status != 200) return qr.errorMessage();

            req.setAttribute("doctor", toMap(dr.json()));
            req.setAttribute("slot", toMap(slot));
            req.setAttribute("quote", toMap(qr.json()));
            return null;
        } catch (IOException e) {
            return ApiClient.UNAVAILABLE_MSG;
        } catch (RuntimeException e) {
            return "Unexpected response from a backend service.";
        }
    }

    static Map<String, Object> toMap(JsonObject o) {
        return GSON.fromJson(o, new TypeToken<Map<String, Object>>() {}.getType());
    }

    static int toId(String s) {
        try {
            int v = Integer.parseInt(s == null ? "" : s.trim());
            return v > 0 ? v : -1;
        } catch (NumberFormatException e) {
            return -1;
        }
    }

    static void fail(HttpServletRequest req, HttpServletResponse resp, String msg)
            throws ServletException, IOException {
        req.setAttribute("error", msg);
        req.getRequestDispatcher("/error.jsp").forward(req, resp);
    }
}