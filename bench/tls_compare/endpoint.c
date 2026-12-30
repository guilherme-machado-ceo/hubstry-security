/* One fresh TLS connection on an inherited, connected TCP descriptor.
 * No key log, no plaintext capture. Header callbacks are checked by the relay.
 */
#include <openssl/ssl.h>
#include <openssl/err.h>
#include <openssl/pem.h>
#include <openssl/sha.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/time.h>
#include <sys/socket.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "%d: %s\n", __LINE__, #x); \
    ERR_print_errors_fp(stderr); exit(2); } } while (0)
static const char *phase = "handshake";
static unsigned int u16(const unsigned char *p) { return p[0]*256u+p[1]; }
static size_t u24(const unsigned char *p) { return p[0]*65536u+u16(p+1); }

static void trace(int out, int ver, int type, const void *buf, size_t n,
                  SSL *ssl, void *unused) {
    (void)ver; (void)ssl; (void)unused;
    const unsigned char *p = buf;
    if (!out) return;
    if (type == SSL3_RT_HEADER) {
        CHECK(n == 5);
        printf("record %s %u %u\n", phase, p[0], u16(p+3)+5);
    } else if (type == SSL3_RT_ALERT) {
        CHECK(n == 2 && p[1] == SSL_AD_CLOSE_NOTIFY);
        puts("close_notify");
    } else if (type == SSL3_RT_HANDSHAKE) {
        CHECK(n >= 4 && u24(p+1) == n-4);
        printf("message %u %zu\n", p[0], n);
        if (p[0] == SSL3_MT_CERTIFICATE_VERIFY) {
            CHECK(n >= 8 && u16(p+6) == n-8);
            printf("signature %04x %u\n", u16(p+4), u16(p+6));
        }
        if (p[0] != SSL3_MT_CERTIFICATE) return;
        CHECK(n >= 8 && p[4] == 0 && u24(p+5) == n-8);
        for (size_t i=8; i<n;) {
            CHECK(n-i >= 3);
            size_t len=u24(p+i);
            i+=3;
            CHECK(len && n-i >= len+2);
            unsigned char hash[SHA256_DIGEST_LENGTH];
            CHECK(SHA256(p+i, len, hash));
            printf("credential %zu ", len);
            for (size_t j=0; j<sizeof(hash); ++j) printf("%02x", hash[j]);
            puts("");
            i+=len;
            size_t ext=u16(p+i);
            CHECK(n-i >= 2+ext);
            i+=2+ext;
        }
    }
}

int main(int argc, char **argv) {
    CHECK(argc==5);
    int fd=atoi(argv[1]), client=!strcmp(argv[2],"client");
    int raw=!strcmp(argv[3],"rpk"), chain=!strcmp(argv[3],"chain");
    int len=atoi(argv[4]);
    CHECK(len>0 && len<=16384);
    struct timeval timeout={20,0};
    CHECK(!setsockopt(fd,SOL_SOCKET,SO_RCVTIMEO,&timeout,sizeof(timeout)));
    CHECK(!setsockopt(fd,SOL_SOCKET,SO_SNDTIMEO,&timeout,sizeof(timeout)));
    SSL_CTX *ctx=SSL_CTX_new(TLS_method());
    CHECK(ctx);
    CHECK(SSL_CTX_set_min_proto_version(ctx,TLS1_3_VERSION));
    CHECK(SSL_CTX_set_max_proto_version(ctx,TLS1_3_VERSION));
    CHECK(SSL_CTX_set_ciphersuites(ctx,"TLS_AES_256_GCM_SHA384"));
    CHECK(SSL_CTX_set1_groups_list(ctx,"X25519MLKEM768"));
    CHECK(SSL_CTX_set1_sigalgs_list(ctx,"mldsa65"));
    CHECK(SSL_CTX_set_num_tickets(ctx,0));
    SSL_CTX_set_session_cache_mode(ctx,SSL_SESS_CACHE_OFF);
    SSL_CTX_set_mode(ctx,SSL_MODE_NO_AUTO_CHAIN);
    SSL_CTX_set_verify(ctx,SSL_VERIFY_PEER|SSL_VERIFY_FAIL_IF_NO_PEER_CERT,NULL);
    SSL_CTX_set_msg_callback(ctx,trace);
    const char *peer=client?"server.pem":"client.pem";
    BIO *bio=BIO_new_file(peer,"r");
    CHECK(bio);
    X509 *pin=PEM_read_bio_X509(bio,NULL,NULL,NULL);
    BIO_free(bio);
    CHECK(pin);
    EVP_PKEY *pub=X509_get0_pubkey(pin);
    CHECK(pub && EVP_PKEY_is_a(pub,"ML-DSA-65"));
    if (raw) {
        unsigned char t=TLSEXT_cert_type_rpk;
        CHECK(SSL_CTX_dane_enable(ctx)>0);
        CHECK(SSL_CTX_set1_client_cert_type(ctx,&t,1));
        CHECK(SSL_CTX_set1_server_cert_type(ctx,&t,1));
    } else {
        const char *own = client ? (chain?"client.chain":"client.pem")
                                 : (chain?"server.chain":"server.pem");
        CHECK(SSL_CTX_use_certificate_chain_file(ctx,own));
        CHECK(SSL_CTX_load_verify_file(ctx,chain?"root.pem":peer));
        if (!chain) CHECK(X509_VERIFY_PARAM_set_flags(SSL_CTX_get0_param(ctx),
                                                     X509_V_FLAG_PARTIAL_CHAIN));
    }
    CHECK(SSL_CTX_use_PrivateKey_file(ctx,client?"client.key":"server.key",SSL_FILETYPE_PEM));
    if (!raw) CHECK(SSL_CTX_check_private_key(ctx));
    SSL *s=SSL_new(ctx);
    CHECK(s && SSL_set_fd(s,fd));
    if (raw) {
        CHECK(SSL_dane_enable(s,client?"server.test":NULL)>0);
        CHECK(SSL_add_expected_rpk(s,pub));
    } else {
        CHECK(SSL_set1_host(s,client?"server.test":"client.test"));
    }
    if (client) CHECK(SSL_set_tlsext_host_name(s,"server.test"));
    /* Synchronize outside the measured socket, after credential loading. */
    puts("ready"); fflush(stdout);
    CHECK(getchar()=='G');
    CHECK((client?SSL_connect(s):SSL_accept(s))==1);
    CHECK(SSL_get_verify_result(s)==X509_V_OK && !SSL_session_reused(s));
    CHECK(SSL_version(s)==TLS1_3_VERSION);
    CHECK(!strcmp(SSL_get_cipher(s),"TLS_AES_256_GCM_SHA384"));
    const char *group=SSL_get0_group_name(s);
    CHECK(group && !strcmp(group,"X25519MLKEM768"));
    if (raw) {
        CHECK(SSL_get_negotiated_client_cert_type(s)==TLSEXT_cert_type_rpk);
        CHECK(SSL_get_negotiated_server_cert_type(s)==TLSEXT_cert_type_rpk);
        CHECK(SSL_get0_peer_rpk(s) && EVP_PKEY_eq(SSL_get0_peer_rpk(s),pub)==1);
    } else {
        X509 *cert=SSL_get0_peer_certificate(s);
        CHECK(cert && EVP_PKEY_is_a(X509_get0_pubkey(cert),"ML-DSA-65"));
        if (!chain) CHECK(X509_cmp(cert,pin)==0);
    }
    printf("verified %s %s %s\n",SSL_get_version(s),SSL_get_cipher(s),group);
    unsigned char body[16384];
    phase="data";
    if (client) {
        memset(body,0x41,len);
        CHECK(SSL_write(s,body,len)==len);
        phase="close";
        int ret=SSL_read(s,body,sizeof(body));
        CHECK(ret==0 && SSL_get_error(s,ret)==SSL_ERROR_ZERO_RETURN);
    } else {
        CHECK(SSL_read(s,body,sizeof(body))==len);
        for (int i=0;i<len;i++) CHECK(body[i]==0x41);
        phase="close";
    }
    int done=SSL_shutdown(s);
    if (done==0) done=SSL_shutdown(s);
    CHECK(done==1 && SSL_get_shutdown(s)==(SSL_SENT_SHUTDOWN|SSL_RECEIVED_SHUTDOWN));
    puts("complete"); fflush(stdout);
    SSL_free(s); SSL_CTX_free(ctx); X509_free(pin); close(fd);
    return 0;
}
