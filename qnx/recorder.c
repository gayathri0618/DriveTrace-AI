
/* DriveTrace AI - QNX Multi-Vehicle Event Recorder
   QNX SDP 8.0 + SLOG2 Integration
*/

#define _POSIX_C_SOURCE 200809L

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <time.h>
#include <math.h>
#include <errno.h>
#include <stdarg.h>
#include <stdint.h>

#include <sys/socket.h>
#include <netinet/in.h>
#include <sys/stat.h>
#include <sys/slog2.h>

#include <openssl/evp.h>


/* ==========================================
   CONFIGURATION
   ========================================== */

#define PORT 9000
#define CARS 8
#define CAPACITY 256

#define PRE 10.0
#define POST 10.0
#define GAP 0.5

#ifndef ROOT
#define ROOT "/data/drivetrace"
#endif

#define RECORD_DIR ROOT "/recordings"
#define EVENT_DIR ROOT "/events"

#define MAX_LOG (2L * 1024 * 1024)

#define HEADER \
    "timestamp_utc,vehicle_id,speed_kmh," \
    "acceleration_mps2,steering_deg,brake"


/* ==========================================
   QNX SLOG2 LOGGING
   ========================================== */

static slog2_buffer_t log_buffer;
static int log_ready = 0;


/* Register a QNX SLOG2 buffer */

static int init_slog2(void)
{
    slog2_buffer_set_config_t config = {0};
    slog2_buffer_t handles[1];

    config.buffer_set_name = "DriveTraceAI";
    config.num_buffers = 1;
    config.verbosity_level = SLOG2_INFO;

    config.buffer_config[0].buffer_name = "events";
    config.buffer_config[0].num_pages = 4;

    if (slog2_register(&config, handles, 0) == -1) {
        perror("SLOG2 registration failed");
        return 0;
    }

    log_buffer = handles[0];
    log_ready = 1;

    slog2c(
        log_buffer,
        0,
        SLOG2_INFO,
        "DriveTrace AI recorder initialized"
    );

    return 1;
}


/* Common formatted SLOG2 logging function */

static void slog_event(
    uint8_t severity,
    const char *format,
    ...
)
{
    if (!log_ready) {
        return;
    }

    va_list args;

    va_start(args, format);

    vslog2f(
        log_buffer,
        0,
        severity,
        format,
        args
    );

    va_end(args);
}


/* ==========================================
   SENSOR READING STRUCTURE
   ========================================== */

typedef struct {

    char timestamp[32];

    double tick;

    double speed;

    double acceleration;

    double steering;

    char brake[8];

} Reading;


/* ==========================================
   INDIVIDUAL VEHICLE STATE
   ========================================== */

typedef struct {

    char id[16];

    char log_path[256];

    char event_path[256];

    FILE *log;

    FILE *event;

    Reading history[CAPACITY];

    int head;

    int count;

    int abnormal;

    int pre_ok;

    int post_count;

    double start;

    double last;

    unsigned long records;

    unsigned sequence;

} Vehicle;


/* Eight independent vehicle states */

static Vehicle cars[CARS];


/* ==========================================
   CREATE STORAGE DIRECTORIES
   ========================================== */

static int make_dir(const char *path)
{
    if (mkdir(path, 0755) == 0) {
        return 1;
    }

    struct stat st;

    return errno == EEXIST &&
           stat(path, &st) == 0 &&
           S_ISDIR(st.st_mode);
}


/* ==========================================
   TIMESTAMP GENERATION
   ========================================== */

static int stamp(Reading *r)
{
    struct timespec wall;
    struct timespec mono;
    struct tm utc;

    char base[24];

    if (clock_gettime(CLOCK_REALTIME, &wall) ||
        clock_gettime(CLOCK_MONOTONIC, &mono)) {
        return 0;
    }

    if (!gmtime_r(&wall.tv_sec, &utc) ||
        !strftime(base, sizeof base,
                  "%Y-%m-%dT%H:%M:%S", &utc)) {
        return 0;
    }

    snprintf(
        r->timestamp,
        sizeof r->timestamp,
        "%s.%03dZ",
        base,
        (int)(wall.tv_nsec / 1000000)
    );

    r->tick =
        (double)mono.tv_sec +
        mono.tv_nsec / 1e9;

    return 1;
}


/* ==========================================
   WRITE CSV READING
   ========================================== */

static int row(
    FILE *f,
    const Vehicle *v,
    const Reading *r,
    const char *stage
)
{
    if (fprintf(
            f,
            "%s,%s,%.2f,%.2f,%.2f,%s",
            r->timestamp,
            v->id,
            r->speed,
            r->acceleration,
            r->steering,
            r->brake
        ) < 0) {
        return 0;
    }

    if (stage && fprintf(f, ",%s", stage) < 0) {
        return 0;
    }

    return fputc('\n', f) != EOF &&
           fflush(f) == 0;
}


/* ==========================================
   FEATURE 1: CONTINUOUS RECORDING
   ========================================== */

static int open_log(Vehicle *v)
{
    v->log = fopen(v->log_path, "a+");

    if (!v->log ||
        fseek(v->log, 0, SEEK_END)) {
        return 0;
    }

    long size = ftell(v->log);

    if (size < 0) {
        return 0;
    }

    if (size == 0 &&
        (fprintf(v->log, HEADER "\n") < 0 ||
         fflush(v->log))) {
        return 0;
    }

    return 1;
}


/* Continuously record every received reading */

static int continuous(
    Vehicle *v,
    const Reading *r
)
{
    long size = ftell(v->log);

    if (size < 0) {
        return 0;
    }

    if (size >= MAX_LOG) {

        char old[300];

        snprintf(old, sizeof old,
                 "%s.old", v->log_path);

        int ok = fclose(v->log) == 0;

        v->log = NULL;

        if (!ok ||
            rename(v->log_path, old) ||
            !open_log(v)) {
            return 0;
        }
    }

    if (!row(v->log, v, r, NULL)) {
        return 0;
    }

    v->records++;

    return 1;
}


/* ==========================================
   PER-VEHICLE ROLLING BUFFER
   ========================================== */

static int oldest(const Vehicle *v)
{
    return (
        v->head -
        v->count +
        CAPACITY
    ) % CAPACITY;
}


static void prune(Vehicle *v, double now)
{
    while (
        v->count &&
        now - v->history[oldest(v)].tick > PRE
    ) {
        v->count--;
    }
}


static void remember(
    Vehicle *v,
    const Reading *r
)
{
    prune(v, r->tick);

    v->history[v->head] = *r;

    v->head = (v->head + 1) % CAPACITY;

    if (v->count < CAPACITY) {
        v->count++;
    }
}


/* ==========================================
   SMART EVENT DETECTION
   ========================================== */

static const char *detect(const Reading *r)
{
    if (r->acceleration <= -10.0) {
        return "SUSPECTED_COLLISION";
    }

    if (!strcmp(r->brake, "ON") &&
        r->acceleration <= -6.0) {
        return "HARSH_BRAKING";
    }

    if (fabs(r->steering) >= 45.0) {
        return "SUDDEN_STEERING";
    }

    return NULL;
}


/* ==========================================
   FEATURE 3: SHA-256 CHECKSUM
   ========================================== */

static int checksum(const char *path)
{
    FILE *f = fopen(path, "rb");

    if (!f) {
        slog_event(
            SLOG2_ERROR,
            "Cannot open event file for checksum: %s",
            path
        );
        return 0;
    }

    EVP_MD_CTX *ctx = EVP_MD_CTX_new();

    unsigned char buf[4096];
    unsigned char hash[EVP_MAX_MD_SIZE];

    unsigned len = 0;
    size_t n;

    int ok =
        ctx &&
        EVP_DigestInit_ex(
            ctx,
            EVP_sha256(),
            NULL
        ) == 1;

    while (
        ok &&
        (n = fread(buf, 1, sizeof buf, f)) != 0
    ) {
        ok = EVP_DigestUpdate(ctx, buf, n) == 1;
    }

    if (ferror(f)) {
        ok = 0;
    }

    if (ok) {
        ok =
            EVP_DigestFinal_ex(ctx, hash, &len) == 1 &&
            len == 32;
    }

    EVP_MD_CTX_free(ctx);
    fclose(f);

    if (!ok) {
        slog_event(
            SLOG2_ERROR,
            "SHA-256 calculation failed: %s",
            path
        );
        return 0;
    }

    char out[320];
    char tmp[340];

    snprintf(out, sizeof out, "%s.sha256", path);
    snprintf(tmp, sizeof tmp, "%s.part", out);

    f = fopen(tmp, "w");

    if (!f) {
        slog_event(
            SLOG2_ERROR,
            "Cannot create checksum file: %s",
            tmp
        );
        return 0;
    }

    for (unsigned i = 0; i < len; i++) {
        if (fprintf(f, "%02x", hash[i]) < 0) {
            ok = 0;
        }
    }

    if (fputc('\n', f) == EOF ||
        fflush(f) ||
        fsync(fileno(f))) {
        ok = 0;
    }

    if (fclose(f)) {
        ok = 0;
    }

    if (!ok || rename(tmp, out)) {
        remove(tmp);

        slog_event(
            SLOG2_ERROR,
            "Could not save SHA-256 file: %s",
            out
        );

        return 0;
    }

    printf("[SHA-256 GENERATED] %s\n", out);

    slog_event(
        SLOG2_INFO,
        "SHA-256 generated successfully: %s",
        out
    );

    return 1;
}


/* ==========================================
   FEATURE 2: EVENT PRESERVATION
   ========================================== */

static void finish(
    Vehicle *v,
    int complete
)
{
    if (!v->event) {
        return;
    }

    int ok = fflush(v->event) == 0;

    if (fsync(fileno(v->event))) {
        ok = 0;
    }

    if (fclose(v->event)) {
        ok = 0;
    }

    v->event = NULL;

    char final[300];

    complete =
        complete &&
        ok &&
        v->pre_ok;

    snprintf(
        final,
        sizeof final,
        "%s%s",
        v->event_path,
        complete
            ? ".csv"
            : ".incomplete.csv"
    );

    char tmp[300];

    snprintf(
        tmp,
        sizeof tmp,
        "%s.part",
        v->event_path
    );

    if (rename(tmp, final)) {
        perror("Event rename");

        slog_event(
            SLOG2_ERROR,
            "Event file rename failed: %s",
            tmp
        );

        return;
    }

    printf(
        "[%s] %s | post readings: %d\n",
        complete
            ? "EVENT PRESERVED"
            : "INCOMPLETE EVENT",
        final,
        v->post_count
    );

    slog_event(
        complete ? SLOG2_INFO : SLOG2_WARNING,
        "%s: %s | post readings: %d",
        complete
            ? "EVENT PRESERVED"
            : "INCOMPLETE EVENT",
        final,
        v->post_count
    );

    if (!checksum(final)) {
        fprintf(stderr, "Checksum failed: %s\n", final);
    }
}


/* Start new incident preservation */

static void start_event(
    Vehicle *v,
    const Reading *r,
    const char *reason
)
{
    char tmp[300];
    char id[16];

    strcpy(id, v->id);

    snprintf(
        v->event_path,
        sizeof v->event_path,
        "%s/%s_%lld_%ld_%u_%s",
        EVENT_DIR,
        id,
        (long long)time(NULL),
        (long)getpid(),
        ++v->sequence,
        reason
    );

    snprintf(
        tmp,
        sizeof tmp,
        "%s.part",
        v->event_path
    );

    v->event = fopen(tmp, "w");

    if (!v->event) {
        perror("Create event");

        slog_event(
            SLOG2_ERROR,
            "Cannot create event file for %s",
            v->id
        );

        return;
    }

    v->start = r->tick;
    v->post_count = 0;

    prune(v, r->tick);

    v->pre_ok =
        v->count > 0 &&
        r->tick -
        v->history[oldest(v)].tick >= PRE - GAP;

    printf(
        "\n[INCIDENT DETECTED] %s %s "
        "| pre readings: %d\n",
        v->id,
        reason,
        v->count
    );

    slog_event(
        SLOG2_WARNING,
        "INCIDENT DETECTED: %s | %s | speed %.2f | acceleration %.2f | steering %.2f | brake %s",
        v->id,
        reason,
        r->speed,
        r->acceleration,
        r->steering,
        r->brake
    );

    if (fprintf(v->event, HEADER ",stage\n") < 0) {
        finish(v, 0);
        return;
    }

    for (int i = 0; i < v->count; i++) {

        int index = (oldest(v) + i) % CAPACITY;

        if (!row(
                v->event,
                v,
                &v->history[index],
                "PRE_EVENT"
            )) {
            finish(v, 0);
            return;
        }
    }

    if (!row(v->event, v, r, "EVENT")) {
        finish(v, 0);
    }
}


/* ==========================================
   RESET VEHICLE SESSION
   ========================================== */

static void reset(Vehicle *v)
{
    finish(v, 0);

    v->head = 0;
    v->count = 0;
    v->abnormal = 0;
    v->last = 0;
}


/* ==========================================
   RECEIVE AND VALIDATE TELEMETRY
   ========================================== */

static int process(const char *msg)
{
    Reading r = {0};

    char id[16];
    char extra;

    int fields = sscanf(
        msg,
        "%15[^,],%lf,%lf,%lf,%7[^,\r\n]%c",
        id,
        &r.speed,
        &r.acceleration,
        &r.steering,
        r.brake,
        &extra
    );

    if (fields != 5 ||
        !isfinite(r.speed) ||
        !isfinite(r.acceleration) ||
        !isfinite(r.steering) ||
        r.speed < 0 ||
        r.speed > 100 ||
        fabs(r.steering) > 90 ||
        fabs(r.acceleration) > 100 ||
        (strcmp(r.brake, "ON") &&
         strcmp(r.brake, "OFF"))) {

        fprintf(stderr, "Rejected telemetry: %s\n", msg);

        slog_event(
            SLOG2_WARNING,
            "Rejected invalid telemetry message"
        );

        return 1;
    }

    Vehicle *v = NULL;

    for (int i = 0; i < CARS; i++) {
        if (!strcmp(id, cars[i].id)) {
            v = &cars[i];
            break;
        }
    }

    if (!v) {
        fprintf(stderr, "Unknown vehicle: %s\n", id);

        slog_event(
            SLOG2_WARNING,
            "Unknown vehicle received: %s",
            id
        );

        return 1;
    }

    if (!stamp(&r)) {
        perror("Timestamp");
        return 0;
    }

    if (!continuous(v, &r)) {
        perror("Continuous recording");

        slog_event(
            SLOG2_ERROR,
            "Continuous recording failed for %s",
            v->id
        );

        return 0;
    }

    if (v->last && r.tick - v->last > GAP) {
        reset(v);
    }

    v->last = r.tick;

    const char *reason = detect(&r);

    if (v->event) {

        if (!row(v->event, v, &r, "POST_EVENT")) {
            finish(v, 0);
        } else {
            v->post_count++;

            if (r.tick - v->start >= POST) {
                finish(v, 1);
            }
        }

    } else if (reason && !v->abnormal) {

        start_event(v, &r, reason);
    }

    v->abnormal = reason != NULL;

    remember(v, &r);

    static double last_status;

    if (r.tick - last_status >= 1) {

        last_status = r.tick;

        printf("\n--- LIVE VEHICLE RECORDING ---\n");

        for (int i = 0; i < CARS; i++) {

            printf(
                "%s | Recorded: %lu | "
                "Buffer: %d | Event: %s\n",
                cars[i].id,
                cars[i].records,
                cars[i].count,
                cars[i].event
                    ? "CAPTURING"
                    : "IDLE"
            );
        }

        fflush(stdout);
    }

    return 1;
}


/* ==========================================
   MAIN TCP SERVER
   ========================================== */

int main(void)
{
    int server = -1;

    int result = EXIT_FAILURE;

    /* Initialize QNX SLOG2 */

    if (!init_slog2()) {
        fprintf(
            stderr,
            "Continuing without SLOG2 logging\n"
        );
    } else {
        puts("[SLOG2 READY] QNX system logging enabled");
    }

    /* Create QNX storage directories */

    if (!make_dir(ROOT) ||
        !make_dir(RECORD_DIR) ||
        !make_dir(EVENT_DIR)) {

        perror("Storage directories");

        slog_event(
            SLOG2_ERROR,
            "Failed to create recorder storage directories"
        );

        goto cleanup;
    }

    /* Initialize all eight vehicles */

    for (int i = 0; i < CARS; i++) {

        Vehicle *v = &cars[i];

        snprintf(
            v->id,
            sizeof v->id,
            "CAR-%03d",
            i + 1
        );

        snprintf(
            v->log_path,
            sizeof v->log_path,
            "%s/CAR-%03d_telemetry.csv",
            RECORD_DIR,
            i + 1
        );

        if (!open_log(v)) {
            perror("Open recording");

            slog_event(
                SLOG2_ERROR,
                "Cannot open continuous recording for %s",
                v->id
            );

            goto cleanup;
        }

        printf("[RECORDING READY] %s\n", v->log_path);
    }

    /* Create TCP socket */

    server = socket(AF_INET, SOCK_STREAM, 0);

    if (server < 0) {
        perror("Socket");

        slog_event(
            SLOG2_ERROR,
            "TCP socket creation failed"
        );

        goto cleanup;
    }

    int one = 1;

    struct sockaddr_in addr = {0};

    addr.sin_family = AF_INET;
    addr.sin_port = htons(PORT);
    addr.sin_addr.s_addr = htonl(INADDR_ANY);

    if (setsockopt(
            server,
            SOL_SOCKET,
            SO_REUSEADDR,
            &one,
            sizeof one
        ) ||
        bind(
            server,
            (struct sockaddr *)&addr,
            sizeof addr
        ) ||
        listen(server, 5)) {

        perror("Server setup");

        slog_event(
            SLOG2_ERROR,
            "TCP server setup failed on port %d",
            PORT
        );

        goto cleanup;
    }

    puts("\n========================================");
    puts("DriveTrace AI - QNX Multi-Vehicle Recorder");
    puts("========================================");

    puts("TCP server port: 9000");
    puts("Supported vehicles: 8");
    puts("Continuous recording: ENABLED");
    puts("Smart event detection: ENABLED");
    puts("Event preservation: ENABLED");
    puts("Pre-event history: 10 seconds");
    puts("Post-event capture: 10 seconds");
    puts("Checksum: SHA-256");
    puts("QNX SLOG2 logging: ENABLED");
    puts("========================================");

    slog_event(
        SLOG2_INFO,
        "DriveTrace AI recorder started | TCP port %d | vehicles %d",
        PORT,
        CARS
    );

    int running = 1;

    /* Accept simulator connections */

    while (running) {

        puts("\nWaiting for vehicle simulator...");
        fflush(stdout);

        int client = accept(server, NULL, NULL);

        if (client < 0) {

            if (errno == EINTR) {
                continue;
            }

            perror("Accept");

            slog_event(
                SLOG2_ERROR,
                "TCP accept failed"
            );

            break;
        }

        puts("Highway simulator connected!");

        slog_event(
            SLOG2_INFO,
            "Highway simulator connected"
        );

        char buf[1024];
        char line[256];

        size_t used = 0;

        int discard = 0;

        /* Receive live telemetry */

        while (running) {

            ssize_t n = recv(
                client,
                buf,
                sizeof buf,
                0
            );

            if (n < 0 && errno == EINTR) {
                continue;
            }

            if (n <= 0) {

                if (n < 0) {
                    perror("Receive failed");

                    slog_event(
                        SLOG2_WARNING,
                        "TCP receive failed"
                    );
                }

                break;
            }

            /* Reconstruct complete TCP messages */

            for (
                ssize_t i = 0;
                i < n && running;
                i++
            ) {

                if (buf[i] == '\n') {

                    if (!discard) {
                        line[used] = '\0';
                        running = process(line);
                    }

                    used = 0;
                    discard = 0;

                } else if (!discard) {

                    if (!buf[i] ||
                        used == sizeof line - 1) {

                        discard = 1;

                        slog_event(
                            SLOG2_WARNING,
                            "Oversized telemetry message discarded"
                        );

                    } else {
                        line[used++] = buf[i];
                    }
                }
            }
        }

        close(client);

        /* Reset vehicle buffers after disconnect */

        for (int i = 0; i < CARS; i++) {
            reset(&cars[i]);
        }

        puts("Simulator disconnected.");

        slog_event(
            SLOG2_INFO,
            "Highway simulator disconnected; vehicle sessions reset"
        );
    }


/* ==========================================
   CLEANUP
   ========================================== */

cleanup:

    if (server >= 0) {
        close(server);
    }

    for (int i = 0; i < CARS; i++) {

        finish(&cars[i], 0);

        if (cars[i].log) {
            fclose(cars[i].log);
            cars[i].log = NULL;
        }
    }

    slog_event(
        SLOG2_INFO,
        "DriveTrace AI recorder shutting down"
    );

    if (log_ready) {
        slog2_reset();
        log_ready = 0;
    }

    return result;
}
