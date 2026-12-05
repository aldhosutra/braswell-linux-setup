// b20e-screen - run on the Mac. While it runs, a virtual 16:9 screen exists and the built-in
// display mirrors it, so Sunshine sends a 16:9 picture: no black bars on a 16:9 TV.
// When it exits, however it exits, the virtual screen disappears and macOS puts the
// built-in display back as it was. b20e-stream starts and stops it with the stream.
//
//   b20e-screen [WIDTH HEIGHT]    default 1280 720; Control-C or kill ends it
//
// Build once (needs the Xcode command-line tools, which Homebrew installs):
//   clang -fobjc-arc -O2 -framework Foundation -framework CoreGraphics b20e-screen.m -o b20e-screen
//
// Uses CGVirtualDisplay, an undocumented macOS API (the one BetterDisplay and DeskPad use),
// so a macOS update may break it.
#import <Foundation/Foundation.h>
#import <CoreGraphics/CoreGraphics.h>
#include <signal.h>

@interface CGVirtualDisplayDescriptor : NSObject
@property(retain, nonatomic) dispatch_queue_t queue;
@property(retain, nonatomic) NSString *name;
@property(nonatomic) unsigned int maxPixelsWide;
@property(nonatomic) unsigned int maxPixelsHigh;
@property(nonatomic) CGSize sizeInMillimeters;
@property(nonatomic) unsigned int productID;
@property(nonatomic) unsigned int vendorID;
@property(nonatomic) unsigned int serialNum;
@property(copy, nonatomic) void (^terminationHandler)(id, id);
@end

@interface CGVirtualDisplayMode : NSObject
- (instancetype)initWithWidth:(unsigned int)width height:(unsigned int)height refreshRate:(double)refreshRate;
@end

@interface CGVirtualDisplaySettings : NSObject
@property(nonatomic) unsigned int hiDPI;
@property(retain, nonatomic) NSArray *modes;
@end

@interface CGVirtualDisplay : NSObject
- (instancetype)initWithDescriptor:(CGVirtualDisplayDescriptor *)descriptor;
- (BOOL)applySettings:(CGVirtualDisplaySettings *)settings;
@property(readonly, nonatomic) unsigned int displayID;
@end

static CGDirectDisplayID builtin = kCGNullDirectDisplay;

static CGDirectDisplayID find_builtin(void) {
    CGDirectDisplayID ids[16];
    uint32_t n = 0;
    if (CGGetOnlineDisplayList(16, ids, &n) != kCGErrorSuccess) return kCGNullDirectDisplay;
    for (uint32_t i = 0; i < n; i++)
        if (CGDisplayIsBuiltin(ids[i])) return ids[i];
    return kCGNullDirectDisplay;
}

static BOOL online(CGDirectDisplayID d) {
    CGDirectDisplayID ids[16];
    uint32_t n = 0;
    if (CGGetOnlineDisplayList(16, ids, &n) != kCGErrorSuccess) return NO;
    for (uint32_t i = 0; i < n; i++)
        if (ids[i] == d) return YES;
    return NO;
}

static CGError mirror(CGDirectDisplayID of) {   // builtin mirrors `of`; kCGNullDirectDisplay stops
    CGDisplayConfigRef cfg;
    CGError e = CGBeginDisplayConfiguration(&cfg);
    if (e != kCGErrorSuccess) return e;
    CGConfigureDisplayMirrorOfDisplay(cfg, builtin, of);
    return CGCompleteDisplayConfiguration(cfg, kCGConfigureForSession);
}

static void finish(void) {
    mirror(kCGNullDirectDisplay);   // the screen also goes away on exit; this makes it immediate
    fprintf(stderr, "b20e-screen: virtual screen removed\n");
    exit(0);
}

// Signals are handled on the main queue, not in a signal handler, so the display calls are safe.
static void on_signal(int sig) {
    signal(sig, SIG_IGN);
    dispatch_source_t src = dispatch_source_create(DISPATCH_SOURCE_TYPE_SIGNAL, sig, 0, dispatch_get_main_queue());
    dispatch_source_set_event_handler(src, ^{ finish(); });
    dispatch_resume(src);
    static dispatch_source_t keep[8];   // sources must stay alive
    static int n = 0;
    if (n < 8) keep[n++] = src;
}

int main(int argc, const char *argv[]) {
    @autoreleasepool {
        unsigned int w = 1280, h = 720;
        if (argc == 3) { w = (unsigned int)atoi(argv[1]); h = (unsigned int)atoi(argv[2]); }
        else if (argc != 1) { fprintf(stderr, "usage: b20e-screen [WIDTH HEIGHT]\n"); return 2; }
        if (w < 640 || h < 360 || w > 7680 || h > 4320) { fprintf(stderr, "b20e-screen: bad size\n"); return 2; }

        builtin = find_builtin();
        if (builtin == kCGNullDirectDisplay) { fprintf(stderr, "b20e-screen: no built-in display found\n"); return 1; }
        if (!NSClassFromString(@"CGVirtualDisplay")) {
            fprintf(stderr, "b20e-screen: this macOS has no CGVirtualDisplay\n"); return 1;
        }

        CGVirtualDisplayDescriptor *desc = [[CGVirtualDisplayDescriptor alloc] init];
        desc.queue = dispatch_get_main_queue();
        desc.name = [NSString stringWithFormat:@"TV %ux%u", w, h];
        desc.maxPixelsWide = w;
        desc.maxPixelsHigh = h;
        desc.sizeInMillimeters = CGSizeMake(531.0, 531.0 * h / w);   // about a 24" screen
        desc.vendorID = 0xB20E;
        desc.productID = 0x0169;
        desc.serialNum = 1;
        desc.terminationHandler = ^(id a, id b) { (void)a; (void)b; };

        CGVirtualDisplay *display = [[CGVirtualDisplay alloc] initWithDescriptor:desc];
        if (!display) { fprintf(stderr, "b20e-screen: could not create the virtual screen\n"); return 1; }
        CGVirtualDisplaySettings *settings = [[CGVirtualDisplaySettings alloc] init];
        settings.hiDPI = 0;
        settings.modes = @[[[CGVirtualDisplayMode alloc] initWithWidth:w height:h refreshRate:60]];
        if (![display applySettings:settings]) { fprintf(stderr, "b20e-screen: could not set %ux%u\n", w, h); return 1; }

        CGDirectDisplayID vid = display.displayID;
        for (int i = 0; i < 50 && !online(vid); i++) usleep(100000);   // up to 5 s to come online
        if (!online(vid)) { fprintf(stderr, "b20e-screen: the virtual screen did not come online\n"); return 1; }

        on_signal(SIGINT);
        on_signal(SIGTERM);
        on_signal(SIGHUP);

        CGError e = mirror(vid);
        if (e != kCGErrorSuccess) { fprintf(stderr, "b20e-screen: mirroring failed (error %d)\n", e); return 1; }
        printf("b20e-screen: built-in display mirrors a %ux%u virtual screen (display %u)\n", w, h, vid);
        fflush(stdout);

        dispatch_main();   // keep the screen alive until a signal ends us
    }
}
